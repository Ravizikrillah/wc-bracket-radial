import os
import urllib.request
import urllib.parse
import time

# Map short country names to Wikipedia filenames for Football Association crests
ASSOCIATION_CREST_MAP = {
    "GER": "Deutscher_Fußball-Bund_logo.svg",
    "PAR": "Asociación_Paraguaya_de_Fútbol_logo.svg",
    "FRA": "French_Football_Federation_logo.svg",
    "SWE": "Swedish_Football_Association_logo.svg",
    "RSA": "South_African_Football_Association_logo.svg",
    "CAN": "Canada_Soccer_logo.svg",
    "NED": "KNVB_logo_2014.svg",
    "MAR": "Royal_Moroccan_Football_Federation_logo.svg",
    "POR": "Federação_Portuguesa_de_Futebol.svg",
    "CRO": "Croatian_Football_Federation_logo.svg",
    "ESP": "Spain_national_football_team_crest.svg",
    "AUT": "Austrian_Football_Association_logo.svg",
    "USA": "United_States_Soccer_Federation_logo.svg",
    "BIH": "Football_Association_of_Bosnia_and_Herzegovina_logo.svg",
    "BEL": "Royal_Belgian_Football_Association_logo.svg",
    "SEN": "Fédération_Sénégalaise_de_Football.svg",
    "BRA": "Confederação_Brasileira_de_Futebol_logo.svg",
    "JPN": "Japan_national_football_team_crest.svg",
    "CIV": "Fédération_Ivoirienne_de_Football_logo.svg",
    "NOR": "Norway_Football_Association_logo.svg",
    "MEX": "Federación_Mexicana_de_Fútbol_Asociación_logo.svg",
    "ECU": "Federación_Ecuatoriana_de_Fútbol_logo.svg",
    "ENG": "England_national_football_team_crest.svg",
    "COD": "Fédération_Congolaise_de_Football-Association_logo.svg",
    "ARG": "Asociación_del_Fútbol_Argentino_logo.svg",
    "CPV": "Federação_Caboverdiana_de_Futebol_logo.svg",
    "AUS": "Football_Australia_logo.svg",
    "EGY": "Egyptian_Football_Association_logo.svg",
    "SUI": "Swiss_Football_Association_logo.svg",
    "ALG": "Fédération_Algérienne_de_Football.svg",
    "COL": "Federación_Colombiana_de_Fútbol_logo.svg",
    "GHA": "Ghana_Football_Association_logo.svg"
}

os.makedirs("assets/crests", exist_ok=True)

# User-Agent to avoid blocking by Wikipedia
HEADERS = {
    'User-Agent': 'WorldCupBracketApp/1.0 (contact: admin@example.com) urllib/Python'
}

def download_crest(country, filename):
    url = f"https://en.wikipedia.org/wiki/Special:FilePath/{filename}?width=120"
    filepath = f"assets/crests/{country.lower()}.png"
    
    # URL encode path properly to handle non-ascii characters (like á, é, ß, ñ)
    parsed = urllib.parse.urlparse(url)
    quoted_path = urllib.parse.quote(parsed.path)
    url_quoted = urllib.parse.urlunparse((parsed.scheme, parsed.netloc, quoted_path, parsed.params, parsed.query, parsed.fragment))
    
    retries = 3
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url_quoted, headers=HEADERS)
            with urllib.request.urlopen(req) as response:
                with open(filepath, 'wb') as out_file:
                    out_file.write(response.read())
            print(f"Downloaded crest for {country} successfully.")
            time.sleep(2.0)  # Sleep 2 seconds to avoid Wikipedia rate limits (429)
            return True
        except Exception as e:
            print(f"Attempt {attempt+1} failed for {country} ({url_quoted}): {e}")
            time.sleep(3.0)
    return False

print("Downloading official association crests from Wikipedia FilePath API...")
for country, filename in ASSOCIATION_CREST_MAP.items():
    download_crest(country, filename)

print("Crests download task complete.")
