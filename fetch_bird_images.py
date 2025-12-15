import requests
import json
import time

# Konfigurera User-Agent för att undvika 403-fel
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
}


# Funktion för att hämta upp till 5 bild-URL:er från Wikimedia Commons
def fetch_bird_image_urls(bird_name, max_images=5):
    # Använd Wikipedia API för att hitta artikeln och alla dess bilder
    try:
        # Sök på svenska Wikipedia
        search_url = f"https://sv.wikipedia.org/w/api.php"

        # Först, hitta rätt artikel
        search_params = {
            "action": "query",
            "format": "json",
            "list": "search",
            "srsearch": bird_name,
            "srlimit": 1,
        }

        response = requests.get(search_url, params=search_params, headers=headers)
        response.raise_for_status()
        data = response.json()

        print(f"Söker bilder för {bird_name}...")

        if (
            "query" in data
            and "search" in data["query"]
            and len(data["query"]["search"]) > 0
        ):
            page_title = data["query"]["search"][0]["title"]
            print(f"Hittade artikel: {page_title}")

            # Hämta alla bilder från artikeln
            image_params = {
                "action": "query",
                "format": "json",
                "titles": page_title,
                "prop": "images",
                "imlimit": 50,  # Hämta upp till 50 bilder
            }

            img_response = requests.get(
                search_url, params=image_params, headers=headers
            )
            img_response.raise_for_status()
            img_data = img_response.json()

            pages = img_data.get("query", {}).get("pages", {})
            image_urls = []

            for page_id, page_info in pages.items():
                if "images" in page_info:
                    images = page_info["images"]
                    print(f"Hittade {len(images)} bilder i artikeln")

                    # Filtrera bara .jpg, .jpeg och .png filer
                    image_titles = [
                        img["title"]
                        for img in images
                        if any(
                            img["title"].lower().endswith(ext)
                            for ext in [".jpg", ".jpeg", ".png"]
                        )
                    ]

                    # Hämta URL:er för upp till max_images bilder
                    for i, img_title in enumerate(image_titles[:max_images]):
                        try:
                            # Hämta bildinfo
                            info_params = {
                                "action": "query",
                                "format": "json",
                                "titles": img_title,
                                "prop": "imageinfo",
                                "iiprop": "url",
                                "iiurlwidth": 1000,
                            }

                            info_response = requests.get(
                                search_url, params=info_params, headers=headers
                            )
                            info_response.raise_for_status()
                            info_data = info_response.json()

                            info_pages = info_data.get("query", {}).get("pages", {})
                            for _, info_page in info_pages.items():
                                if (
                                    "imageinfo" in info_page
                                    and len(info_page["imageinfo"]) > 0
                                ):
                                    image_url = info_page["imageinfo"][0].get("url")
                                    if image_url:
                                        print(f"Hittade bild {i+1}: {image_url}")
                                        image_urls.append(image_url)

                                        time.sleep(0.3)  # Kort paus mellan API-anrop
                        except Exception as e:
                            print(f"Fel vid hämtning av bild {i+1}: {e}")
                            continue

                    if image_urls:
                        print(f"Hittade {len(image_urls)} bild-URL:er för {bird_name}")
                        return image_urls
                    else:
                        print(f"Kunde inte hitta några bild-URL:er för {bird_name}")
                        return []

        print(f"Kunde inte hitta bilder för {bird_name}")
        return []
    except requests.exceptions.RequestException as e:
        print(f"Fel vid förfrågan för {bird_name}: {e}")
        return []
    except Exception as e:
        print(f"Fel vid bearbetning av {bird_name}: {e}")
        return []


# Läs in befintlig birds.json
print("Läser in birds.json...")
with open("birds.json", "r", encoding="utf-8") as f:
    bird_data = json.load(f)

print(f"Hittade {len(bird_data)} fåglar i databasen")

# Hitta fåglar som har färre än 5 bilder
MAX_IMAGES = 5
birds_needing_images = [
    bird
    for bird in bird_data
    if len(bird.get("images", [])) < MAX_IMAGES
]
print(f"Antal fåglar med färre än {MAX_IMAGES} bilder: {len(birds_needing_images)}")

# Hämta bild-URL:er för fåglar som behöver fler bilder
fetched = 0
failed = 0

for bird in birds_needing_images:
    bird_name = bird["name"]
    existing_images = bird.get("images", [])
    needed = MAX_IMAGES - len(existing_images)
    print(f"\n--- Bearbetar {bird_name} (har {len(existing_images)}, behöver {needed} till) ---")

    image_urls = fetch_bird_image_urls(bird_name, max_images=MAX_IMAGES + 5)  # Hämta extra för att filtrera

    if image_urls:
        # Filtrera bort URL:er som redan finns
        new_urls = [url for url in image_urls if url not in existing_images]
        # Ta bara så många som behövs
        new_urls = new_urls[:needed]

        if new_urls:
            if "images" in bird:
                bird["images"].extend(new_urls)
            else:
                bird["images"] = new_urls
            print(f"Lade till {len(new_urls)} nya bilder")
            fetched += 1
        else:
            print(f"Inga nya unika bilder hittades")
            failed += 1
    else:
        failed += 1

    time.sleep(1)  # Vänta 1 sekund mellan fåglar för att undvika rate-limiting

# Spara uppdaterad metadata till JSON-fil
print("\nSparar uppdaterad birds.json...")
with open("birds.json", "w", encoding="utf-8") as f:
    json.dump(bird_data, f, ensure_ascii=False, indent=4)

print(f"\nKlar!")
print(f"Hämtade URL:er för: {fetched} fåglar")
print(f"Misslyckades: {failed}")
print(
    f"Totalt antal fåglar med bilder: {len([b for b in bird_data if b.get('images') and len(b.get('images', [])) > 0])}"
)
