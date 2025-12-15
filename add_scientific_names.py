import json
import requests
import time
import re

# Konfigurera User-Agent för Wikipedia API
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def get_scientific_name(bird_name):
    """Hämta vetenskapligt namn från Wikipedia"""
    try:
        search_url = "https://sv.wikipedia.org/w/api.php"

        # Sök efter artikel
        search_params = {
            "action": "query",
            "format": "json",
            "list": "search",
            "srsearch": bird_name,
            "srlimit": 1,
        }

        response = requests.get(
            search_url, params=search_params, headers=headers, timeout=10
        )
        response.raise_for_status()
        data = response.json()

        if (
            "query" in data
            and "search" in data["query"]
            and len(data["query"]["search"]) > 0
        ):
            page_title = data["query"]["search"][0]["title"]

            # Hämta Wikidata ID från artikeln
            wikidata_params = {
                "action": "query",
                "format": "json",
                "titles": page_title,
                "prop": "pageprops",
            }

            wd_response = requests.get(
                search_url, params=wikidata_params, headers=headers, timeout=10
            )
            wd_response.raise_for_status()
            wd_data = wd_response.json()

            pages = wd_data.get("query", {}).get("pages", {})
            for page_id, page_info in pages.items():
                if (
                    "pageprops" in page_info
                    and "wikibase_item" in page_info["pageprops"]
                ):
                    wikidata_id = page_info["pageprops"]["wikibase_item"]

                    # Hämta data från Wikidata
                    wikidata_url = f"https://www.wikidata.org/wiki/Special:EntityData/{wikidata_id}.json"
                    wd_entity_response = requests.get(
                        wikidata_url, headers=headers, timeout=10
                    )
                    wd_entity_response.raise_for_status()
                    entity_data = wd_entity_response.json()

                    if (
                        "entities" in entity_data
                        and wikidata_id in entity_data["entities"]
                    ):
                        entity = entity_data["entities"][wikidata_id]

                        # P225 är "taxon name" (vetenskapligt namn) i Wikidata
                        if "claims" in entity and "P225" in entity["claims"]:
                            scientific_name = entity["claims"]["P225"][0]["mainsnak"][
                                "datavalue"
                            ]["value"]
                            print(f"✓ {bird_name}: {scientific_name}")
                            return scientific_name

            # Försök alternativ metod: hämta från första stycket i artikeln
            extract_params = {
                "action": "query",
                "format": "json",
                "titles": page_title,
                "prop": "extracts",
                "exintro": True,
                "explaintext": True,
            }

            extract_response = requests.get(
                search_url, params=extract_params, headers=headers, timeout=10
            )
            extract_response.raise_for_status()
            extract_data = extract_response.json()

            pages = extract_data.get("query", {}).get("pages", {})
            for page_id, page_info in pages.items():
                if "extract" in page_info:
                    extract = page_info["extract"]
                    # Leta efter latinsk binomial nomenklatur (Genus species)
                    match = re.search(r"\(([A-Z][a-z]+ [a-z]+)\)", extract)
                    if match:
                        scientific_name = match.group(1)
                        print(f"✓ {bird_name}: {scientific_name} (från extract)")
                        return scientific_name

        print(f"✗ {bird_name}: Kunde inte hitta vetenskapligt namn")
        return None

    except Exception as e:
        print(f"✗ {bird_name}: Fel - {e}")
        return None


# Läs in birds.json
print("Läser in birds.json...")
with open("birds.json", "r", encoding="utf-8") as f:
    birds = json.load(f)

print(f"Hittade {len(birds)} fåglar\n")

# Lägg till vetenskapliga namn
updated = 0
failed = 0

for i, bird in enumerate(birds):
    bird_name = bird["name"]
    print(f"[{i+1}/{len(birds)}] ", end="")

    # Skippa om redan har vetenskapligt namn
    if "scientificName" in bird and bird["scientificName"]:
        print(f"⊙ {bird_name}: Har redan vetenskapligt namn ({bird['scientificName']})")
        continue

    scientific_name = get_scientific_name(bird_name)

    if scientific_name:
        bird["scientificName"] = scientific_name
        updated += 1
    else:
        bird["scientificName"] = ""
        failed += 1

    # Paus för att inte överbelasta API:et
    time.sleep(0.5)

# Spara uppdaterad fil
print("\nSparar uppdaterad birds.json...")
with open("birds.json", "w", encoding="utf-8") as f:
    json.dump(birds, f, ensure_ascii=False, indent=4)

print(f"\n✓ Klart!")
print(f"Uppdaterade: {updated}")
print(f"Misslyckades: {failed}")
print(
    f"Totalt med vetenskapligt namn: {len([b for b in birds if b.get('scientificName')])}"
)
