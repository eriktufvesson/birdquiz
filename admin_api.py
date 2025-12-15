from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
import requests
import time
import re

app = Flask(__name__)
CORS(app)

BIRDS_FILE = "birds.json"
BLOCKLIST_FILE = "blocked_images.json"

HEADERS = {
    "User-Agent": "BirdQuiz/1.0 (https://github.com/birdquiz; contact@example.com)"
}

# Nyckelord som indikerar oönskade bilder
EXCLUDE_PATTERNS = [
    r"egg", r"ägg", r"nest", r"bo\b", r"map", r"karta", r"range", r"utbredning",
    r"distribution", r"painting", r"målning", r"illustration", r"drawing",
    r"teckning", r"sketch", r"icon", r"logo", r"stamp", r"frimärke", r"coin",
    r"mynt", r"fossil", r"skeleton", r"skelett", r"skull", r"taxidermy",
    r"uppstoppad", r"museum", r"diagram", r"chart", r"graph", r"flag",
    r"coat.of.arms", r"heraldic", r"specimen", r"anatomy", r"feather",
    r"fjäder", r"track", r"spår", r"footprint",
]
EXCLUDE_REGEX = re.compile("|".join(EXCLUDE_PATTERNS), re.IGNORECASE)


def load_birds():
    with open(BIRDS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_birds(birds):
    with open(BIRDS_FILE, "w", encoding="utf-8") as f:
        json.dump(birds, f, ensure_ascii=False, indent=4)


def load_blocklist():
    try:
        with open(BLOCKLIST_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def save_blocklist(blocklist):
    with open(BLOCKLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(list(blocklist), f, ensure_ascii=False, indent=4)


def add_to_blocklist(url):
    blocklist = load_blocklist()
    blocklist.add(url)
    save_blocklist(blocklist)


# Hämta alla fåglar
@app.route("/api/birds", methods=["GET"])
def get_birds():
    birds = load_birds()
    return jsonify(birds)


# Hämta en specifik fågel
@app.route("/api/birds/<int:index>", methods=["GET"])
def get_bird(index):
    birds = load_birds()
    if 0 <= index < len(birds):
        return jsonify(birds[index])
    return jsonify({"error": "Fågel hittades inte"}), 404


# Uppdatera en fågel
@app.route("/api/birds/<int:index>", methods=["PUT"])
def update_bird(index):
    birds = load_birds()
    if 0 <= index < len(birds):
        data = request.json
        birds[index] = data
        save_birds(birds)
        return jsonify({"success": True, "bird": birds[index]})
    return jsonify({"error": "Fågel hittades inte"}), 404


# Ta bort en fågel
@app.route("/api/birds/<int:index>", methods=["DELETE"])
def delete_bird(index):
    birds = load_birds()
    if 0 <= index < len(birds):
        deleted_bird = birds.pop(index)
        save_birds(birds)
        return jsonify({"success": True, "deleted": deleted_bird})
    return jsonify({"error": "Fågel hittades inte"}), 404


# Lägg till en ny fågel
@app.route("/api/birds", methods=["POST"])
def add_bird():
    birds = load_birds()
    new_bird = request.json

    # Sätt standardvärden om de saknas
    if "difficulty" not in new_bird:
        new_bird["difficulty"] = "medium"
    if "confusionSpecies" not in new_bird:
        new_bird["confusionSpecies"] = []
    if "images" not in new_bird:
        new_bird["images"] = []

    birds.append(new_bird)
    save_birds(birds)
    return jsonify({"success": True, "bird": new_bird, "index": len(birds) - 1})


# Ta bort en bild från en fågel
@app.route("/api/birds/<int:index>/images/<int:image_index>", methods=["DELETE"])
def delete_image(index, image_index):
    birds = load_birds()
    if 0 <= index < len(birds):
        bird = birds[index]
        if "images" in bird and 0 <= image_index < len(bird["images"]):
            deleted_image = bird["images"].pop(image_index)
            save_birds(birds)
            # Lägg till i blocklistan så den inte hämtas igen
            add_to_blocklist(deleted_image)
            return jsonify({"success": True, "deleted": deleted_image})
    return jsonify({"error": "Bild hittades inte"}), 404


# Hämta bilder för en fågel
@app.route("/api/birds/<int:index>/fetch-images", methods=["POST"])
def fetch_images_endpoint(index):
    birds = load_birds()
    if 0 <= index < len(birds):
        bird = birds[index]
        bird_name = bird["name"]
        scientific_name = bird.get("scientificName")
        data = request.json or {}
        max_images = data.get("max_images", 3)

        existing_images = bird.get("images", [])
        needed = max_images - len(existing_images)

        if needed <= 0:
            return jsonify({"success": True, "bird": bird, "new_images": [], "message": "Har redan tillräckligt med bilder"})

        image_urls = fetch_bird_images(bird_name, scientific_name, max_images + 3)

        if image_urls:
            new_urls = [url for url in image_urls if url not in existing_images][:needed]

            if new_urls:
                if "images" not in bird:
                    bird["images"] = []
                bird["images"].extend(new_urls)

                birds[index] = bird
                save_birds(birds)
                return jsonify({"success": True, "bird": bird, "new_images": new_urls})
            else:
                return jsonify({"success": True, "bird": bird, "new_images": [], "message": "Inga nya unika bilder hittades"})
        else:
            return jsonify({"error": "Kunde inte hämta bilder"}), 400
    return jsonify({"error": "Fågel hittades inte"}), 404


def is_valid_bird_image(filename, url):
    """Kontrollera om bilden troligen är ett foto på fågeln."""
    text_to_check = f"{filename} {url}"
    if EXCLUDE_REGEX.search(text_to_check):
        return False
    if not any(filename.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png"]):
        return False
    return True


def fetch_wikimedia_images(search_term, max_images=5):
    """Sök bilder på Wikimedia Commons."""
    images = []
    try:
        search_url = "https://commons.wikimedia.org/w/api.php"
        search_params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": "6",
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

            extmetadata = imageinfo.get("extmetadata", {})
            categories = extmetadata.get("Categories", {}).get("value", "").lower()
            if any(bad in categories for bad in ["illustration", "drawing", "painting", "map", "diagram", "egg"]):
                continue

            images.append(url)

        return images
    except Exception as e:
        print(f"Wikimedia-fel: {e}")
        return []


def fetch_inaturalist_images(scientific_name, max_images=3):
    """Hämta bilder från iNaturalist API."""
    images = []
    if not scientific_name:
        return []

    try:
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

        obs_url = "https://api.inaturalist.org/v1/observations"
        obs_params = {
            "taxon_id": taxon_id,
            "photos": "true",
            "quality_grade": "research",
            "per_page": 10,
            "order_by": "votes",
        }

        obs_response = requests.get(obs_url, params=obs_params, headers=HEADERS, timeout=15)
        obs_response.raise_for_status()
        obs_data = obs_response.json()

        for obs in obs_data.get("results", []):
            if len(images) >= max_images:
                break
            for photo in obs.get("photos", []):
                if len(images) >= max_images:
                    break
                url = photo.get("url", "")
                if url:
                    url = url.replace("square", "medium")
                    if url not in images:
                        images.append(url)

        return images
    except Exception as e:
        print(f"iNaturalist-fel: {e}")
        return []


def fetch_bird_images(bird_name, scientific_name=None, max_images=3):
    """Hämta bilder från flera källor."""
    all_images = []
    blocklist = load_blocklist()

    def add_if_valid(url):
        if url and url not in all_images and url not in blocklist:
            all_images.append(url)

    # Sök med vetenskapligt namn först
    if scientific_name:
        wikimedia_sci = fetch_wikimedia_images(scientific_name, max_images=max_images + 5)
        for url in wikimedia_sci:
            add_if_valid(url)

    # Komplettera med svenskt namn
    if len(all_images) < max_images:
        wikimedia_sv = fetch_wikimedia_images(bird_name, max_images=max_images + 5)
        for url in wikimedia_sv:
            add_if_valid(url)

    # Sök på iNaturalist om vi behöver fler
    if len(all_images) < max_images and scientific_name:
        time.sleep(0.5)
        inat_images = fetch_inaturalist_images(scientific_name, max_images=max_images + 3)
        for url in inat_images:
            add_if_valid(url)

    return all_images[:max_images]


# Servera admin-gränssnittet
@app.route("/")
def admin_interface():
    return send_from_directory(".", "admin.html")


if __name__ == "__main__":
    # Port 5000 används ofta av macOS AirPlay Receiver
    app.run(debug=True, port=5001)
