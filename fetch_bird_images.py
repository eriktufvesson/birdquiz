#!/usr/bin/env python3
"""
Hämtar fågelbilder från Wikimedia Commons och iNaturalist.
Filtrerar bort oönskade bilder (ägg, kartor, illustrationer etc).
"""

import requests
import json
import time
import re

HEADERS = {
    "User-Agent": "BirdQuiz/1.0 (https://github.com/birdquiz; contact@example.com)"
}

BLOCKLIST_FILE = "blocked_images.json"


def load_blocklist():
    try:
        with open(BLOCKLIST_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()

# Nyckelord som indikerar oönskade bilder
EXCLUDE_PATTERNS = [
    r"egg",
    r"ägg",
    r"nest",
    r"bo\b",
    r"map",
    r"karta",
    r"range",
    r"utbredning",
    r"distribution",
    r"painting",
    r"målning",
    r"illustration",
    r"drawing",
    r"teckning",
    r"sketch",
    r"icon",
    r"logo",
    r"stamp",
    r"frimärke",
    r"coin",
    r"mynt",
    r"fossil",
    r"skeleton",
    r"skelett",
    r"skull",
    r"taxidermy",
    r"uppstoppad",
    r"museum",
    r"diagram",
    r"chart",
    r"graph",
    r"flag",
    r"coat.of.arms",
    r"heraldic",
    r"specimen",
    r"anatomy",
    r"feather",
    r"fjäder",
    r"track",
    r"spår",
    r"footprint",
]

EXCLUDE_REGEX = re.compile("|".join(EXCLUDE_PATTERNS), re.IGNORECASE)


def is_valid_bird_image(filename, url):
    """Kontrollera om bilden troligen är ett foto på fågeln."""
    # Kontrollera filnamn och URL mot exkluderingsmönster
    text_to_check = f"{filename} {url}"
    if EXCLUDE_REGEX.search(text_to_check):
        return False

    # Måste vara ett bildformat
    if not any(filename.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png"]):
        return False

    return True


def fetch_wikimedia_images(search_term, max_images=5):
    """Sök bilder på Wikimedia Commons."""
    images = []

    try:
        # Sök direkt på Wikimedia Commons
        search_url = "https://commons.wikimedia.org/w/api.php"

        search_params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": "6",  # File namespace
            "gsrsearch": f'filetype:bitmap {search_term}',
            "gsrlimit": 30,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": 800,
        }

        response = requests.get(search_url, params=search_params, headers=HEADERS, timeout=15)
        response.raise_for_status()
        data = response.json()

        pages = data.get("query", {}).get("pages", {})

        for page_id, page_info in pages.items():
            if len(images) >= max_images:
                break

            title = page_info.get("title", "")
            imageinfo = page_info.get("imageinfo", [{}])[0]
            url = imageinfo.get("url", "")

            if not url or not is_valid_bird_image(title, url):
                continue

            # Kolla metadata för att undvika illustrationer
            extmetadata = imageinfo.get("extmetadata", {})
            categories = extmetadata.get("Categories", {}).get("value", "").lower()

            if any(
                bad in categories
                for bad in ["illustration", "drawing", "painting", "map", "diagram", "egg"]
            ):
                continue

            images.append(url)

        return images

    except Exception as e:
        print(f"  Wikimedia-fel: {e}")
        return []


def fetch_inaturalist_images(scientific_name, max_images=3):
    """Hämta bilder från iNaturalist API."""
    images = []

    if not scientific_name:
        return []

    try:
        # Först, hitta taxon ID
        taxon_url = "https://api.inaturalist.org/v1/taxa"
        taxon_params = {"q": scientific_name, "rank": "species", "per_page": 1}

        response = requests.get(taxon_url, params=taxon_params, headers=HEADERS, timeout=15)
        response.raise_for_status()
        data = response.json()

        results = data.get("results", [])
        if not results:
            return []

        taxon_id = results[0].get("id")
        if not taxon_id:
            return []

        # Hämta observationer med foton
        obs_url = "https://api.inaturalist.org/v1/observations"
        obs_params = {
            "taxon_id": taxon_id,
            "photos": "true",
            "quality_grade": "research",  # Endast verifierade observationer
            "per_page": 10,
            "order_by": "votes",  # Mest uppröstade först
        }

        obs_response = requests.get(obs_url, params=obs_params, headers=HEADERS, timeout=15)
        obs_response.raise_for_status()
        obs_data = obs_response.json()

        for obs in obs_data.get("results", []):
            if len(images) >= max_images:
                break

            photos = obs.get("photos", [])
            for photo in photos:
                if len(images) >= max_images:
                    break

                # Hämta medium-storlek (bättre kvalitet än square)
                url = photo.get("url", "")
                if url:
                    # Byt från square till medium storlek
                    url = url.replace("square", "medium")
                    if url not in images:
                        images.append(url)

        return images

    except Exception as e:
        print(f"  iNaturalist-fel: {e}")
        return []


def fetch_bird_images(bird_name, scientific_name=None, max_images=3):
    """Hämta bilder från flera källor."""
    all_images = []
    blocklist = load_blocklist()

    def add_if_valid(url):
        if url and url not in all_images and url not in blocklist:
            all_images.append(url)
            return True
        return False

    print(f"  Söker på Wikimedia Commons...")

    # Sök med vetenskapligt namn först (mer precist)
    if scientific_name:
        wikimedia_sci = fetch_wikimedia_images(scientific_name, max_images=max_images + 5)
        added = sum(1 for url in wikimedia_sci if add_if_valid(url))
        print(f"    Hittade {added} med vetenskapligt namn")

    # Komplettera med svenskt namn om det behövs
    if len(all_images) < max_images:
        wikimedia_sv = fetch_wikimedia_images(bird_name, max_images=max_images + 5)
        for url in wikimedia_sv:
            add_if_valid(url)
        print(f"    Totalt {len(all_images)} från Wikimedia")

    # Sök på iNaturalist om vi behöver fler
    if len(all_images) < max_images and scientific_name:
        print(f"  Söker på iNaturalist...")
        time.sleep(0.5)  # Rate limiting
        inat_images = fetch_inaturalist_images(scientific_name, max_images=max_images + 3)
        added = sum(1 for url in inat_images if add_if_valid(url))
        print(f"    Hittade {added} från iNaturalist")

    return all_images[:max_images]


def main():
    MAX_IMAGES = 3

    print("Läser in birds.json...")
    with open("birds.json", "r", encoding="utf-8") as f:
        bird_data = json.load(f)

    print(f"Hittade {len(bird_data)} fåglar i databasen")

    # Hitta fåglar som behöver fler bilder
    birds_needing_images = [
        bird for bird in bird_data if len(bird.get("images", [])) < MAX_IMAGES
    ]
    print(f"Antal fåglar med färre än {MAX_IMAGES} bilder: {len(birds_needing_images)}")

    fetched = 0
    failed = 0

    for bird in birds_needing_images:
        bird_name = bird["name"]
        scientific_name = bird.get("scientificName")
        existing_images = bird.get("images", [])
        needed = MAX_IMAGES - len(existing_images)

        print(f"\n--- {bird_name} ({scientific_name or 'inget vetenskapligt namn'}) ---")
        print(f"    Har {len(existing_images)}, behöver {needed} till")

        image_urls = fetch_bird_images(
            bird_name, scientific_name=scientific_name, max_images=needed + 3
        )

        if image_urls:
            # Filtrera bort URL:er som redan finns
            new_urls = [url for url in image_urls if url not in existing_images][:needed]

            if new_urls:
                if "images" not in bird:
                    bird["images"] = []
                bird["images"].extend(new_urls)
                print(f"  Lade till {len(new_urls)} nya bilder")
                fetched += 1
            else:
                print(f"  Inga nya unika bilder hittades")
                failed += 1
        else:
            print(f"  Kunde inte hitta några bilder")
            failed += 1

        time.sleep(1)  # Vänta mellan fåglar

    # Spara
    print("\nSparar uppdaterad birds.json...")
    with open("birds.json", "w", encoding="utf-8") as f:
        json.dump(bird_data, f, ensure_ascii=False, indent=4)

    print(f"\nKlar!")
    print(f"Uppdaterade: {fetched} fåglar")
    print(f"Misslyckades: {failed}")

    total_with_images = len(
        [b for b in bird_data if b.get("images") and len(b.get("images", [])) > 0]
    )
    print(f"Totalt antal fåglar med bilder: {total_with_images}")


if __name__ == "__main__":
    main()
