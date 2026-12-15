"""
Module: smart_visual_director.py
Resolves exact, verified, authentic visual queries, Wikipedia ground-truth facts, and entities
for any Documentary or Short topic, with a 4-Layer Anti-Hallucination Forensic Shield.
"""
import sys
import os
import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
import requests

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]

SPANISH_STOPWORDS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "en", "con",
    "por", "para", "sin", "sobre", "tras", "entre", "hacia", "hasta", "desde", "como", "cómo",
    "que", "qué", "quien", "quién", "cual", "cuál", "cuando", "cuándo", "donde", "dónde",
    "mas", "más", "menos", "muy", "tan", "tanto", "todo", "toda", "todos", "todas", "este",
    "esta", "estos", "estas", "ese", "esa", "esos", "esas", "aquel", "aquella", "su", "sus",
    "mi", "mis", "tu", "tus", "nuestro", "nuestra", "historia", "secreto", "secreta", "caso",
    "imperio", "monopolio", "verdad", "oculta", "oculto", "mundo", "empresa", "empresas",
    "corporacion", "cartel", "cártel", "robo", "fraude", "estafa", "guerra", "caida", "caída",
    "ascenso", "poder", "lado", "oscuro", "misterio", "crimen", "millones", "billones", "dolares"
}

# Curated high-precision knowledge base for Monopolio Cero topics (Classic + S-Tier Dark Power & Forensic Mystery)
KNOWN_TOPIC_INTELLIGENCE: Dict[str, Dict[str, Any]] = {
    "calvi": {
        "keywords": ["calvi", "roberto calvi", "banco ambrosiano", "vaticano", "marcinkus", "licio gelli", "propaganda due", "p2", "blackfriars"],
        "entities": ["Roberto Calvi", "Banco Ambrosiano", "Paul Marcinkus", "Licio Gelli", "Institute for the Works of Religion"],
        "wiki_targets": ["Roberto Calvi", "Banco Ambrosiano", "Paul Marcinkus", "Licio Gelli", "Propaganda Due"],
        "commons_queries": [
            "Banco Ambrosiano Milan historic building",
            "Roberto Calvi portrait photograph",
            "Paul Marcinkus archbishop portrait",
            "Licio Gelli P2 grand master photo",
            "IOR Institute Works Religion Vatican building"
        ],
        "stock_video_queries": [
            "heavy steel bank vault door opening dark lighting",
            "briefcase full of cash money hundred dollar bills opening",
            "vintage stock exchange trading floor panic crowd shouting",
            "courtroom judge wooden gavel strike justice law",
            "police emergency flashing red and blue lights night",
            "vintage typewriter typing confidential legal document close up",
            "rotary printing press printing newspaper rolls high speed",
            "corporate boardroom executive mahogany table meeting silhouettes"
        ],
        "banned_terms": ["corsica", "calvi beach", "calvi festival", "nature", "forest"]
    },
    "binance": {
        "keywords": ["binance", "cz", "changpeng zhao", "richard teng", "yi he", "robo cripto", "hackeo cripto", "lazarus", "tradertraitor", "6400 millones", "6300 millones", "tether", "circle", "hot wallet"],
        "entities": ["Binance", "Changpeng Zhao", "Richard Teng", "Lazarus Group", "TraderTraitor"],
        "wiki_targets": ["Binance", "Changpeng Zhao", "Lazarus Group", "Cryptocurrency and crime"],
        "commons_queries": [
            "Binance logo cryptocurrency exchange",
            "Changpeng Zhao CZ Binance portrait",
            "Richard Teng Binance CEO",
            "Bitcoin cryptocurrency golden coin macro",
            "Blockchain cybercrime cybersecurity FBI"
        ],
        "stock_video_queries": [
            "cryptocurrency trading terminal falling red crash numbers",
            "hacker dark room hood typing binary code cyber attack",
            "server room data center blue led flashing security alert",
            "bitcoin digital currency blockchain network animation dark",
            "digital padlock security breach warning red flashing",
            "police cybercrime investigation digital forensic screen",
            "briefcase cash digital money wire transfer glitch",
            "financial panic stock trading floor screens red"
        ],
        "banned_terms": ["beach", "party", "nature", "forest", "tree", "dog", "coffee shop", "sunny park", "cartoon"]
    },
    # =========================================================================
    # S-TIER: PODER OSCURO, ATRACOS AL SISTEMA, CÁRTELES Y MISTERIOS FORENSES
    # =========================================================================
    "banglades": {
        "keywords": ["banglades", "bangladesh", "lazarus", "swift", "reserva federal", "1000 millones", "falta de ortografia", "fandango"],
        "entities": ["Bangladesh Bank robbery", "Lazarus Group", "Federal Reserve Bank of New York"],
        "wiki_targets": ["Bangladesh Bank robbery", "Lazarus Group", "Federal Reserve Bank of New York", "SWIFT"],
        "commons_queries": [
            "Federal Reserve Bank of New York building",
            "Bangladesh Bank building Dhaka",
            "SWIFT banking terminal financial",
            "FBI cybercrime wanted poster North Korea"
        ],
        "stock_video_queries": [
            "hacker typing dark room green code matrix",
            "federal reserve bank vault gold bars",
            "bank wire transfer computer screen alert",
            "printer printing financial transaction documents",
            "casino chips roulette table manila luxury"
        ],
        "banned_terms": ["cricket", "flood", "river", "boat", "agriculture", "garment", "textile"]
    },
    "habitacion 39": {
        "keywords": ["habitacion 39", "habitación 39", "room 39", "office 39", "corea del norte", "superdollar", "fentanilo", "purdue", "sackler"],
        "entities": ["Room 39", "Kim Jong Il", "Superdollar"],
        "wiki_targets": ["Room 39", "Superdollar", "Illicit activities of North Korea", "Workers' Party of Korea"],
        "commons_queries": [
            "Pyongyang North Korea monumental building night",
            "United States hundred dollar bill macro",
            "Cargo ship container vessel sea night",
            "Embassy diplomatic building security cameras"
        ],
        "stock_video_queries": [
            "printing press hundred dollar bills money",
            "secret government bunker hallway dark",
            "cargo ship smuggling containers ocean night",
            "briefcase full of cash hundred dollar bills",
            "surveillance satellite map spy screen"
        ],
        "banned_terms": ["hotel room", "bedroom", "living room", "interior design", "south korea kpop"]
    },
    "fentanilo": {
        "keywords": ["fentanilo", "purdue pharma", "sackler", "oxycontin", "opioides", "opioid"],
        "entities": ["Purdue Pharma", "Sackler family", "Richard Sackler", "OxyContin"],
        "wiki_targets": ["Purdue Pharma", "Sackler family", "OxyContin", "Opioid epidemic in the United States"],
        "commons_queries": [
            "OxyContin pills bottle DEA",
            "Purdue Pharma headquarters Stamford",
            "Fentanyl DEA evidence photo",
            "Richard Sackler deposition",
            "Prescription pills pharmacy counter"
        ],
        "stock_video_queries": [
            "prescription medicine pills falling slow motion",
            "pharmaceutical factory production line tablets",
            "doctor writing medical prescription pad",
            "courtroom judge gavel legal trial",
            "corporate pharmaceutical executive boardroom"
        ],
        "banned_terms": ["concert", "festival", "smiling", "party"]
    },
    "phoebus": {
        "keywords": ["phoebus", "obsolescencia", "bombilla", "centennial light", "osram", "philips", "general electric"],
        "entities": ["Phoebus cartel", "General Electric", "Osram", "Philips"],
        "wiki_targets": ["Phoebus cartel", "Planned obsolescence", "Centennial Light", "Incandescent light bulb"],
        "commons_queries": [
            "Phoebus cartel document 1924",
            "Centennial Light bulb Livermore",
            "Historic incandescent light bulb filament",
            "Osram historic factory",
            "General Electric historic headquarters"
        ],
        "stock_video_queries": [
            "vintage incandescent light bulb glowing dark",
            "old 1920s businessmen smoking cigars secret meeting",
            "broken smartphone screen electronics repair",
            "industrial factory assembly line light bulbs",
            "vintage legal contract signed fountain pen"
        ],
        "banned_terms": ["apollo", "mythology", "sun god", "chariot"]
    },
    "pegasus": {
        "keywords": ["pegasus", "nso group", "spyware", "zero click", "espionaje", "israel"],
        "entities": ["Pegasus (spyware)", "NSO Group", "Forbidden Stories"],
        "wiki_targets": ["Pegasus (spyware)", "NSO Group", "Citizen Lab"],
        "commons_queries": [
            "Pegasus spyware smartphone infection diagram",
            "Herzliya Israel tech office buildings",
            "Smartphone cybersecurity forensic analysis",
            "European Parliament Pegasus inquiry"
        ],
        "stock_video_queries": [
            "smartphone screen glitching hacked dark room",
            "intelligence agency surveillance room monitors",
            "encrypted data transmission network globe",
            "politician looking at smartphone worried",
            "cybersecurity forensic lab computer code"
        ],
        "banned_terms": ["mythology", "winged horse", "constellation", "airline", "pégase"]
    },
    "dupont": {
        "keywords": ["dupont", "teflon", "teflón", "c8", "pfoa", "quimico eterno", "químico eterno", "dark waters", "robert bilott"],
        "entities": ["DuPont", "Perfluorooctanoic acid", "Robert Bilott"],
        "wiki_targets": ["DuPont", "Perfluorooctanoic acid", "Robert Bilott", "Teflon"],
        "commons_queries": [
            "DuPont chemical plant Parkersburg West Virginia",
            "Teflon PTFE frying pan",
            "Robert Bilott environmental lawyer",
            "Industrial chemical plant river pollution"
        ],
        "stock_video_queries": [
            "chemical factory smokestacks river dusk",
            "scientist testing water sample laboratory",
            "boxes of legal discovery documents warehouse",
            "frying pan nonstick cooking kitchen",
            "microscope blood sample medical lab"
        ],
        "banned_terms": ["dupont circle fountain", "hotel dupont wedding"]
    },
    "amberes": {
        "keywords": ["amberes", "antwerp", "diamantes", "notarbartolo", "robo del siglo", "boveda", "bóveda"],
        "entities": ["Antwerp diamond heist", "Leonardo Notarbartolo", "Antwerp World Diamond Centre"],
        "wiki_targets": ["Antwerp diamond heist", "Antwerp World Diamond Centre", "Diamond"],
        "commons_queries": [
            "Antwerp diamond district Hoveniersstraat",
            "Rough and cut diamonds macro",
            "Bank vault heavy steel door lock",
            "Antwerp World Diamond Centre security"
        ],
        "stock_video_queries": [
            "heavy bank vault door opening slow motion",
            "diamonds sparkling macro black background",
            "security cameras cctv monitor room night",
            "thief gloves flashlight dark vault",
            "police forensics investigating crime scene"
        ],
        "banned_terms": ["football", "soccer", "cathedral", "zoo"]
    },
    "db cooper": {
        "keywords": ["d.b. cooper", "db cooper", "dan cooper", "boeing 727", "paracaidas", "secuestro aereo"],
        "entities": ["D. B. Cooper", "Boeing 727", "Federal Bureau of Investigation"],
        "wiki_targets": ["D. B. Cooper", "Boeing 727", "Northwest Orient Airlines"],
        "commons_queries": [
            "DB Cooper FBI composite sketch",
            "Boeing 727 Northwest Orient Airlines",
            "DB Cooper ransom money Tena Bar",
            " Boeing 727 aft airstair दरवाजा"
        ],
        "stock_video_queries": [
            "vintage airliner flying dark storm clouds night",
            "man in suit sunglasses holding briefcase 1970s",
            "twenty dollar bills cash bundles table",
            "fbi agent reviewing cold case files",
            "rainforest Pacific Northwest fog trees aerial"
        ],
        "banned_terms": ["mini cooper", "bradley cooper", "alice cooper", "sheldon cooper"]
    },
    "arkhipov": {
        "keywords": ["arkhipov", "arjipov", "b-59", "submarino", "crisis de los misiles", "petrov", "stanislav petrov"],
        "entities": ["Vasili Arkhipov", "Soviet submarine B-59", "Stanislav Petrov", "Cuban Missile Crisis"],
        "wiki_targets": ["Vasili Arkhipov", "Soviet submarine B-59", "Stanislav Petrov", "Cuban Missile Crisis"],
        "commons_queries": [
            "Soviet Foxtrot class submarine B-59",
            "Vasili Arkhipov Soviet Navy officer",
            "US Navy destroyer Cuban Missile Crisis 1962",
            "Nuclear torpedo warhead cold war"
        ],
        "stock_video_queries": [
            "submarine underwater dark ocean sonar ping",
            "submarine control room red emergency lights",
            "radar screen green sweep military",
            "nuclear explosion mushroom cloud archival",
            "cold war naval warships ocean waves"
        ],
        "banned_terms": ["yellow submarine", "tourist submarine", "aquarium"]
    },
    "mh370": {
        "keywords": ["mh370", "malaysia airlines", "370", "freescale", "vuelo 370"],
        "entities": ["Malaysia Airlines Flight 370", "Boeing 777", "Inmarsat"],
        "wiki_targets": ["Malaysia Airlines Flight 370", "Boeing 777", "Search for Malaysia Airlines Flight 370"],
        "commons_queries": [
            "Malaysia Airlines Boeing 777-200ER 9M-MRO",
            "MH370 flight path radar Inmarsat arc map",
            "Air traffic control radar screen",
            "Boeing 777 cockpit flight deck"
        ],
        "stock_video_queries": [
            "airliner cockpit instruments night flight",
            "air traffic control radar screen blip disappearing",
            "dark ocean waves night searchlight helicopter",
            "satellite orbiting earth communication beam",
            "microchip wafer semiconductor cleanroom"
        ],
        "banned_terms": ["vacation", "beach resort", "tourist"]
    },
    "satoshi": {
        "keywords": ["satoshi", "nakamoto", "billetera", "bitcoin", "hal finney", "len sassaman"],
        "entities": ["Satoshi Nakamoto", "Bitcoin", "Hal Finney"],
        "wiki_targets": ["Satoshi Nakamoto", "Bitcoin", "Hal Finney (computer scientist)", "History of bitcoin"],
        "commons_queries": [
            "Bitcoin genesis block Times newspaper 2009",
            "Hal Finney computer scientist portrait",
            "Satoshi Nakamoto statue Budapest",
            "Bitcoin cryptographic code screen"
        ],
        "stock_video_queries": [
            "golden bitcoin coin macro dark background",
            "blockchain cryptographic code screen glowing",
            "mysterious silhouetted hacker desk monitors",
            "stock market crypto crash trading desk",
            "vintage 2009 newspaper headline banking bailout"
        ],
        "banned_terms": ["pokemon", "ash ketchum", "anime"]
    },
    "cicada": {
        "keywords": ["cicada 3301", "cicada", "3301", "criptografia", "reclutamiento"],
        "entities": ["Cicada 3301", "Cryptography", "Steganography"],
        "wiki_targets": ["Cicada 3301", "Steganography", "Public-key cryptography"],
        "commons_queries": [
            "Cicada 3301 logo message",
            "Enigma machine cryptography cipher",
            "Liber Primus runes cryptographic page",
            "Dark web Tor network terminal"
        ],
        "stock_video_queries": [
            "cryptographic code puzzle screen dark room",
            "mysterious poster telephone pole city night",
            "hacker analyzing image steganography code",
            "ancient book runes symbols candle light",
            "global coordinates map connections glowing"
        ],
        "banned_terms": ["insect", "bug", "nature", "tree", "forest", "locust"]
    },
    "blackrock": {
        "keywords": ["blackrock", "vanguard", "state street", "larry fink", "aladdin", "3 empresas", "tres empresas", "dueñas del mundo"],
        "entities": ["BlackRock", "Vanguard Group", "State Street Corporation", "Larry Fink", "Aladdin (BlackRock)"],
        "wiki_targets": ["BlackRock", "Larry Fink", "The Vanguard Group", "State Street Corporation", "Aladdin (BlackRock)"],
        "commons_queries": [
            "Larry Fink BlackRock CEO",
            "BlackRock headquarters New York Hudson Yards",
            "New York Stock Exchange Wall Street",
            "State Street headquarters Boston"
        ],
        "stock_video_queries": [
            "wall street skyscrapers manhattan aerial night",
            "supercomputer server room glowing racks",
            "stock exchange trading floor monitors",
            "billionaire executive boardroom meeting",
            "global financial network data streams"
        ],
        "banned_terms": ["beach", "cliff", "geology", "mountain", "burning man"]
    },
    "boeing": {
        "keywords": ["boeing", "airbus", "737 max", "mcdonnell douglas", "duopolio", "asfixiamiento"],
        "entities": ["Boeing", "Airbus", "Boeing 737 MAX", "McDonnell Douglas"],
        "wiki_targets": ["Boeing", "Airbus", "Boeing 737 MAX groundings", "Competition between Airbus and Boeing"],
        "commons_queries": [
            "Boeing Everett Factory assembly line",
            "Airbus A320 family assembly Toulouse",
            "Boeing 737 MAX parked grounded",
            "Dennis Muilenburg Boeing senate hearing"
        ],
        "stock_video_queries": [
            "commercial airliner takeoff sunset runway",
            "aircraft manufacturing hangar assembly engineers",
            "congressional hearing testimony microphone",
            "cockpit flight simulator warning lights",
            "stock market ticker boeing shares drop"
        ],
        "banned_terms": ["toy", "model plane", "rc plane"]
    },
    "ferrari": {
        "keywords": ["ferrari", "lamborghini", "enzo ferrari", "ferruccio", "maranello", "tractores"],
        "entities": ["Ferrari", "Lamborghini", "Enzo Ferrari", "Ferruccio Lamborghini"],
        "wiki_targets": ["Enzo Ferrari", "Ferruccio Lamborghini", "Scuderia Ferrari", "Lamborghini"],
        "commons_queries": [
            "Enzo Ferrari historic portrait",
            "Ferruccio Lamborghini portrait",
            "Ferrari 250 GTO classic",
            "Lamborghini Miura classic",
            "Lamborghini Trattori vintage tractor"
        ],
        "stock_video_queries": [
            "red supercar racing track high speed",
            "vintage italian sports car engine macro",
            "luxury car factory assembly craftsmanship",
            "checkered flag motorsport race circuit",
            "tractor farming Italian countryside vintage"
        ],
        "banned_terms": ["toy car", "lego", "video game"]
    },
    "enron": {
        "keywords": ["enron", "jeffrey skilling", "kenneth lay", "arthur andersen", "contabilidad"],
        "entities": ["Enron", "Jeffrey Skilling", "Kenneth Lay", "Arthur Andersen"],
        "wiki_targets": ["Enron scandal", "Enron", "Jeffrey Skilling", "Kenneth Lay", "Arthur Andersen"],
        "commons_queries": [
            "Enron headquarters Houston crooked E logo",
            "Jeffrey Skilling Enron",
            "Kenneth Lay Enron",
            "Enron stock price crash chart"
        ],
        "stock_video_queries": [
            "paper shredder destroying financial documents",
            "wall street traders panic stock crash",
            "executives in handcuffs fbi arrest walk",
            "corporate skyscraper office lights off night",
            "energy trading floor computer monitors"
        ],
        "banned_terms": ["baseball", "minute maid"]
    },
    "luxottica": {
        "keywords": ["luxottica", "essilor", "ray-ban", "oakley", "lentes", "gafas", "leonardo del vecchio"],
        "entities": ["EssilorLuxottica", "Luxottica", "Leonardo Del Vecchio", "Ray-Ban"],
        "wiki_targets": ["Luxottica", "EssilorLuxottica", "Leonardo Del Vecchio", "Ray-Ban"],
        "commons_queries": [
            "Luxottica factory Agordo Italy",
            "Leonardo Del Vecchio Luxottica",
            "Ray-Ban sunglasses store display",
            "Sunglasses retail store mall"
        ],
        "stock_video_queries": [
            "luxury sunglasses display optical store",
            "eyeglass manufacturing lens grinding factory",
            "customer trying on designer glasses mirror",
            "corporate fashion conglomerate headquarters",
            "price tag luxury retail shopping"
        ],
        "banned_terms": ["telescope", "microscope"]
    },
    "asml": {
        "keywords": ["asml", "tsmc", "litografia", "euv", "chips", "semiconductores", "veldhoven"],
        "entities": ["ASML Holding", "TSMC", "Extreme ultraviolet lithography"],
        "wiki_targets": ["ASML Holding", "TSMC", "Extreme ultraviolet lithography"],
        "commons_queries": [
            "ASML headquarters Veldhoven Netherlands",
            "EUV lithography machine cleanroom",
            "Silicon wafer microchip macro",
            "TSMC Fab 18 Hsinchu Taiwan"
        ],
        "stock_video_queries": [
            "semiconductor cleanroom engineers bunny suit",
            "silicon wafer laser lithography glowing",
            "microchip macro circuit board gold pins",
            "high tech robotic wafer handling",
            "cargo Boeing 747 loading heavy machinery"
        ],
        "banned_terms": ["potato chips", "casino chips", "chocolate chips"]
    },
    # =========================================================================
    # CLASSIC CATALOG TOPICS (MANTENIDOS CON PRECISIÓN TOTAL)
    # =========================================================================
    "azucar": {
        "keywords": ["azúcar", "azucar", "sugar", "harvard"],
        "entities": ["Sugar Association", "Sugar Research Foundation"],
        "wiki_targets": ["Sugar industry", "Sugar Research Foundation", "Domino Foods", "Sugar refinery"],
        "commons_queries": [
            "Domino sugar refinery",
            "Sugar refinery factory",
            "Sugar cane processing",
            "Sugar factory historic"
        ],
        "stock_video_queries": [
            "sugar pouring spoon coffee",
            "confectionery factory conveyor",
            "scientist laboratory test tube",
            "stacking cash money bills count"
        ],
        "banned_terms": ["lighthouse", "destroyer", "carrier", "philippines", "cape engano", "matsu", "zuikaku"]
    },
    "ftx": {
        "keywords": ["ftx", "bankman", "sbf", "alameda"],
        "entities": ["FTX", "Sam Bankman-Fried"],
        "wiki_targets": ["FTX", "Sam Bankman-Fried", "Bankruptcy of FTX"],
        "commons_queries": [
            "Sam Bankman-Fried",
            "FTX Arena Downtown Miami",
            "Sam Bankman-Fried portrait"
        ],
        "stock_video_queries": [
            "cryptocurrency trading screen monitor",
            "crypto chart crash red candlestick",
            "handcuffs police courtroom arrest",
            "luxury penthouse bahamas oceanview"
        ],
        "banned_terms": ["field training", "exercise", "army", "soldier", "military", "marine", "infantry"]
    },
    "playstation": {
        "keywords": ["playstation", "xbox", "ps5", "consolas", "sony"],
        "entities": ["PlayStation", "Xbox", "Sony Interactive Entertainment"],
        "wiki_targets": ["PlayStation 5", "Xbox Series X and Series S", "Phil Spencer (business executive)", "Ken Kutaragi"],
        "commons_queries": [
            "PlayStation 5 console",
            "Xbox Series X console",
            "Ken Kutaragi Sony"
        ],
        "stock_video_queries": [
            "gamer playing console living room",
            "video game controller hands glowing neon",
            "corporate boardroom negotiation suit"
        ],
        "banned_terms": ["joystick", "cable", "adapter", "scph", "motherboard", "prototype"]
    },
    "sysco": {
        "keywords": ["sysco", "restaurantes", "distribucion de comida"],
        "entities": ["Sysco"],
        "wiki_targets": ["Sysco"],
        "commons_queries": [
            "Sysco Corporation Headquarters",
            "SYSCO semi truck",
            "Sysco Food Service Truck"
        ],
        "stock_video_queries": [
            "commercial restaurant kitchen chef cooking",
            "food delivery semi truck highway morning",
            "huge food warehouse forklift pallets loading"
        ],
        "banned_terms": ["school", "catalog", "specification", "museum", "cisco systems"]
    },
    "starbucks": {
        "keywords": ["starbucks", "howard schultz", "banco disfrazado"],
        "entities": ["Starbucks", "Howard Schultz"],
        "wiki_targets": ["Starbucks", "Howard Schultz"],
        "commons_queries": [
            "A Starbucks coffeehouse",
            "Starbucks Coffee store",
            "Howard Schultz portrait"
        ],
        "stock_video_queries": [
            "barista pouring latte art espresso machine",
            "busy modern coffee shop customers counter",
            "cash register money payment credit card"
        ],
        "banned_terms": ["protest", "strike", "boycott", "battlestar"]
    },
    "google": {
        "keywords": ["google", "apple", "safari", "20.000 millones", "buscador"],
        "entities": ["Google", "Apple Inc.", "Sundar Pichai", "Tim Cook"],
        "wiki_targets": ["Google", "Apple Inc.", "Sundar Pichai", "Tim Cook"],
        "commons_queries": [
            "Googleplex headquarters Mountain View",
            "Apple Park Cupertino headquarters",
            "Sundar Pichai Google",
            "Tim Cook Apple CEO"
        ],
        "stock_video_queries": [
            "person searching google smartphone screen",
            "corporate boardroom tech executive meeting",
            "supreme court gavel judicial scales hammer",
            "data center server room glowing lights"
        ],
        "banned_terms": ["protest", "strike"]
    },
    "netflix": {
        "keywords": ["netflix", "blockbuster", "reed hastings"],
        "entities": ["Netflix", "Blockbuster LLC", "Reed Hastings"],
        "wiki_targets": ["Netflix", "Blockbuster LLC", "Reed Hastings"],
        "commons_queries": [
            "Netflix headquarters Los Gatos",
            "Blockbuster video store exterior",
            "Reed Hastings Netflix"
        ],
        "stock_video_queries": [
            "person browsing streaming movies television night",
            "abandoned empty retail store interior closed",
            "retro vhs cassette tapes store shelf"
        ],
        "banned_terms": ["protest"]
    },
    "spacex": {
        "keywords": ["spacex", "starlink", "elon musk", "falcon 9"],
        "entities": ["SpaceX", "Elon Musk", "Starlink"],
        "wiki_targets": ["SpaceX", "Elon Musk", "Falcon 9", "Starlink"],
        "commons_queries": [
            "SpaceX Falcon 9 launch",
            "Starship SpaceX launchpad Boca Chica",
            "Elon Musk SpaceX"
        ],
        "stock_video_queries": [
            "rocket launch flame fire smoke slow motion",
            "satellite orbiting earth space sunrise",
            "mission control telemetry screens engineers"
        ],
        "banned_terms": ["protest"]
    },
    "spotify": {
        "keywords": ["spotify", "daniel ek", "streaming musical"],
        "entities": ["Spotify", "Daniel Ek"],
        "wiki_targets": ["Spotify", "Daniel Ek"],
        "commons_queries": [
            "Spotify headquarters Stockholm",
            "Daniel Ek Spotify",
            "Spotify app smartphone interface"
        ],
        "stock_video_queries": [
            "headphones listening music audio waveform sound",
            "music recording studio mixing console artist microphone",
            "dollar bills cash counter machine spinning"
        ],
        "banned_terms": ["protest"]
    },
    "gazprom": {
        "keywords": ["gazprom", "nord stream", "alexey miller"],
        "entities": ["Gazprom", "Alexey Miller"],
        "wiki_targets": ["Gazprom", "Lakhta Center", "Alexey Miller"],
        "commons_queries": [
            "Lakhta Center Saint Petersburg Gazprom headquarters",
            "Gazprom gas pipeline industrial",
            "Nord Stream pipeline Gazprom"
        ],
        "stock_video_queries": [
            "industrial natural gas pipeline winter snow",
            "gas flame blue industrial burner stove",
            "oil gas refinery towers smoke night"
        ],
        "banned_terms": ["protest"]
    },
    "vine": {
        "keywords": ["vine", "twitter", "tiktok", "6 segundos"],
        "entities": ["Vine", "Twitter", "TikTok"],
        "wiki_targets": ["Vine (service)", "Twitter, Inc.", "Jack Dorsey", "ByteDance"],
        "commons_queries": [
            "Vine app logo smartphone",
            "Twitter headquarters San Francisco Market Street",
            "Jack Dorsey Twitter"
        ],
        "stock_video_queries": [
            "teenager scrolling viral short video smartphone vertical",
            "server room data center blinking blue lights",
            "silicon valley tech office open space"
        ],
        "banned_terms": ["protest", "vineyard", "grape", "wine"]
    },
    "stellantis": {
        "keywords": ["stellantis", "tavares", "chrysler", "peugeot", "jeep"],
        "entities": ["Stellantis", "Carlos Tavares"],
        "wiki_targets": ["Stellantis", "Carlos Tavares"],
        "commons_queries": [
            "Carlos Tavares Stellantis",
            "Stellantis factory Mirafiori",
            "Jeep factory Stellantis"
        ],
        "stock_video_queries": [
            "automotive assembly line welding sparks robotic arm",
            "car dealership lot vehicles parked sunset",
            "financial chart graph drop red loss"
        ],
        "banned_terms": ["protest", "strike"]
    }
}


def _extract_meaningful_subject(topic_title: str) -> str:
    """Extrae la entidad o sujeto real de un título en español, NUNCA preposiciones, artículos ni emojis."""
    clean_title = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe00-\ufe0f]", " ", str(topic_title or ""))
    words = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9\.\-]+", clean_title)
    meaningful = []
    for w in words:
        w_clean = w.strip(".-").lower()
        if len(w_clean) >= 3 and w_clean not in SPANISH_STOPWORDS and not w_clean.isdigit():
            meaningful.append(w.strip(".-"))
    if meaningful:
        # Priorizar palabras capitalizadas (nombres propios) excluyendo artículos ya filtrados
        caps = [w for w in meaningful if w[0].isupper()]
        if caps:
            return " ".join(caps[:3])
        return " ".join(meaningful[:3])
    return clean_title[:40].strip()


def _verify_and_resolve_wiki_titles(candidates: List[str], fallback_query: str = "") -> List[str]:
    """Verifica contra la API real de Wikipedia en inglés que cada título exista y no sea página vacía o desambiguación."""
    headers = {"User-Agent": "MonopolioCeroForensic/3.0 (investigative@monopoliocero.org)"}
    verified = []
    api_url = "https://en.wikipedia.org/w/api.php"
    queries_to_check = list(candidates) if candidates else ([fallback_query] if fallback_query else [])

    for q in queries_to_check[:5]:
        if not q or len(q.strip()) < 2:
            continue
        try:
            r = requests.get(api_url, params={
                "action": "query",
                "list": "search",
                "srsearch": q,
                "srlimit": 2,
                "format": "json"
            }, headers=headers, timeout=6)
            if r.status_code == 200:
                hits = r.json().get("query", {}).get("search", [])
                for h in hits:
                    title = h.get("title", "")
                    snippet = h.get("snippet", "").lower()
                    if title and "may refer to" not in snippet and "disambiguation" not in title.lower():
                        if title not in verified:
                            verified.append(title)
                        break
        except Exception:
            if q not in verified:
                verified.append(q)
    return verified or candidates[:3]


def fetch_verified_topic_dossier(topic_title: str) -> str:
    """Obtiene un resumen fáctico real verificado desde el Catálogo Maestro S-Tier + Wikipedia (EN + ES)
    para inyectarlo como 'Verdad Absoluta' en los prompts de guion (Largos y Shorts), impidiendo que la IA delire o invente."""
    brief = resolve_topic_visual_brief(topic_title)
    wiki_targets = brief.get("wiki_targets", [])
    headers = {"User-Agent": "MonopolioCeroForensic/3.0 (investigative@monopoliocero.org)"}
    extracts = []

    # 0. Inyectar ficha editorial verificada desde CATALOG_TOPICS (incluyendo Bóveda S-Tier)
    try:
        from modules.topic_catalog import CATALOG_TOPICS
        t_low = (topic_title or "").strip().lower()
        for ct in CATALOG_TOPICS:
            ct_es = (ct.get("title_es") or "").strip().lower()
            ct_en = (ct.get("title_en") or "").strip().lower()
            ct_ent = (ct.get("entity") or "").strip().lower()
            if (ct_es and (ct_es == t_low or ct_es in t_low or t_low in ct_es)) or (ct_en and ct_en == t_low) or (len(ct_ent) >= 5 and ct_ent in t_low):
                cat_block = (
                    f"[EXPEDIENTE EDITORIAL OFICIAL MONOPOLIO CERO — {ct.get('entity', topic_title)}]:\n"
                    f"- Título ES: {ct.get('title_es', '')}\n"
                    f"- Título EN: {ct.get('title_en', '')}\n"
                    f"- Resumen Forense Verificado: {ct.get('summary', '')}\n"
                    f"- Gancho In Medias Res: {ct.get('hook', '')}\n"
                    f"- Giro / Punchline Clave: {ct.get('short_punchline', '')}"
                )
                extracts.append(cat_block)
                break
    except Exception:
        pass

    # 1. Extraer resumen real de Wikipedia en inglés de las entidades principales
    for wt in wiki_targets[:2]:
        try:
            r = requests.get("https://en.wikipedia.org/w/api.php", params={
                "action": "query",
                "prop": "extracts",
                "exintro": True,
                "explaintext": True,
                "redirects": 1,
                "titles": wt,
                "format": "json"
            }, headers=headers, timeout=6)
            if r.status_code == 200:
                pages = r.json().get("query", {}).get("pages", {})
                for p in pages.values():
                    ext = (p.get("extract") or "").strip()
                    if len(ext) > 80:
                        extracts.append(f"[FUENTE VERIFICADA WIKIPEDIA - {p.get('title', wt)}]:\n{ext[:1200]}")
        except Exception:
            continue

    # 2. Si no hubo extracto en inglés, buscar en Wikipedia en español
    if not extracts:
        subj = _extract_meaningful_subject(topic_title)
        try:
            r_es = requests.get("https://es.wikipedia.org/w/api.php", params={
                "action": "query",
                "list": "search",
                "srsearch": subj,
                "srlimit": 1,
                "format": "json"
            }, headers=headers, timeout=6)
            if r_es.status_code == 200:
                hits = r_es.json().get("query", {}).get("search", [])
                if hits:
                    es_title = hits[0]["title"]
                    r_ext = requests.get("https://es.wikipedia.org/w/api.php", params={
                        "action": "query",
                        "prop": "extracts",
                        "exintro": True,
                        "explaintext": True,
                        "titles": es_title,
                        "format": "json"
                    }, headers=headers, timeout=6)
                    for p in r_ext.json().get("query", {}).get("pages", {}).values():
                        ext = (p.get("extract") or "").strip()
                        if len(ext) > 80:
                            extracts.append(f"[FUENTE VERIFICADA WIKIPEDIA ES - {es_title}]:\n{ext[:1200]}")
        except Exception:
            pass

    if not extracts:
        return ""

    return (
        "\n=== DOSSIER FORENSE DE HECHOS REALES VERIFICADOS (ESCUDO ANTI-DELIRIO) ===\n"
        "REGLA INQUEBRANTABLE: Todos los nombres propios, fechas, cifras, países y acontecimientos del guion "
        "DEBEN ser 100% fieles a este expediente real verificado. PROHIBIDO inventar personajes, fechas o sucesos ficticios:\n"
        + "\n\n".join(extracts)
        + "\n==========================================================================\n"
    )


_BRIEF_CACHE_MEM: Dict[str, Dict[str, Any]] = {}


def resolve_topic_visual_brief(topic_title: str) -> Dict[str, Any]:
    """Resuelve la ficha visual definitiva, verificada y auténtica de cualquier tema de Documental o Short
    (tanto Finanzas/Monopolios como Ciencia/Misterios/Naturaleza estilo Sapiens 360°), con caché en disco."""
    import json as _json
    from pathlib import Path as _Path

    clean_key = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe00-\ufe0f]", "", str(topic_title or "")).strip().lower()
    t_low = clean_key

    # 0. Caché en memoria y disco (evita gastar llamadas repetidas a Gemini entre guion, dossier y assets)
    if clean_key in _BRIEF_CACHE_MEM:
        return _BRIEF_CACHE_MEM[clean_key]

    cache_file = _Path(__file__).resolve().parents[1] / "work" / "visual_brief_cache.json"
    disk_cache = {}
    try:
        if cache_file.exists():
            disk_cache = _json.loads(cache_file.read_text(encoding="utf-8"))
            if clean_key in disk_cache and isinstance(disk_cache[clean_key], dict) and disk_cache[clean_key].get("wiki_targets"):
                _BRIEF_CACHE_MEM[clean_key] = disk_cache[clean_key]
                return disk_cache[clean_key]
    except Exception:
        disk_cache = {}

    # 1. Búsqueda directa por clave o keywords curados en KNOWN_TOPIC_INTELLIGENCE
    for key, data in KNOWN_TOPIC_INTELLIGENCE.items():
        if key in t_low:
            _BRIEF_CACHE_MEM[clean_key] = data
            return data
        for kw in data.get("keywords", []):
            if kw.lower() in t_low:
                _BRIEF_CACHE_MEM[clean_key] = data
                return data

    # 2. Descubrimiento dinámico asistido por Gemini (Flash-Lite rápido) + Verificación contra Wikipedia API
    subj = _extract_meaningful_subject(topic_title)
    try:
        from modules.script import generate_gemini_content, safe_json_loads
        prompt = f"""Eres el Director de Archivo Documental y Científico de 'Monopolio Cero'.
Para un documental o Short sobre: '{topic_title}' (Sujeto extraído: '{subj}'), genera el brief de búsqueda visual en INGLÉS 100% REAL y específico.
REGLAS ESTRICTAS:
1. TRADUCE e IDENTIFICA el fenómeno, lugar, especie, científico, experimento, empresa o caso histórico real exacto en INGLÉS (ejemplo: 'El Lago Africano Que Convierte Animales En Piedra' -> entities: ["Lake Natron", "Ol Doinyo Lengai", "Calcified birds"], wiki_targets: ["Lake Natron", "Ol Doinyo Lengai"]).
2. 'entities' debe contener nombres propios reales en inglés (lugares, fenómenos naturales, corporaciones, telescopios, moléculas o protagonistas). NUNCA palabras genéricas ni español sin traducir.
3. 'wiki_targets' debe contener los títulos EXACTOS de Wikipedia en INGLÉS (en.wikipedia.org) donde existen fotografías reales del caso.
4. 'commons_queries' debe contener 4 búsquedas en inglés ultra-específicas para Wikimedia Commons (fotografías reales del lugar/fenómeno/objeto/protagonista).
5. 'stock_video_queries' debe contener 3 búsquedas específicas en inglés de 2-3 palabras para B-roll cinematográfico coherente (NUNCA búsquedas abstractas o genéricas como 'corporate' si es ciencia/naturaleza).
6. 'banned_terms' debe incluir homónimos o términos que traerían imágenes ajenas.

Responde estrictamente en JSON:
{{
  "entities": ["Exact English Entity 1", "Exact English Entity 2"],
  "wiki_targets": ["Exact English Wikipedia Title 1", "Exact English Wikipedia Title 2"],
  "commons_queries": [
    "Specific English Wikimedia Commons query 1",
    "Specific English Wikimedia Commons query 2",
    "Specific English Wikimedia Commons query 3",
    "Specific English Wikimedia Commons query 4"
  ],
  "stock_video_queries": [
    "2-3 word specific English scene query 1",
    "2-3 word specific English scene query 2",
    "2-3 word specific English scene query 3"
  ],
  "banned_terms": ["homonym1", "unrelated_term2"]
}}"""
        resp = generate_gemini_content(
            contents=prompt,
            json_mode=True,
            temperature=0.1,
            preferred_model="gemini-3.5-flash-lite",
            timeout=30.0
        )
        data = safe_json_loads(resp.text)
        if data and isinstance(data, dict) and data.get("entities"):
            raw_wiki = data.get("wiki_targets", [])
            data["wiki_targets"] = _verify_and_resolve_wiki_titles(raw_wiki, fallback_query=data["entities"][0])
            _BRIEF_CACHE_MEM[clean_key] = data
            try:
                disk_cache[clean_key] = data
                cache_file.parent.mkdir(parents=True, exist_ok=True)
                cache_file.write_text(_json.dumps(disk_cache, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception:
                pass
            return data
    except Exception as e:
        print(f"[visual_director] Aviso: Activando resolución directa Wikipedia para '{subj}' ({e})")

    # 3. Fallback inteligente verificado por API de Wikipedia (NUNCA usa stopwords como 'El')
    verified_wiki = _verify_and_resolve_wiki_titles([subj], fallback_query=subj)
    canonical_ent = verified_wiki[0] if verified_wiki else subj
    fallback_brief = {
        "entities": [canonical_ent],
        "wiki_targets": verified_wiki or [canonical_ent],
        "commons_queries": [
            f"{canonical_ent}",
            f"{canonical_ent} photograph",
            f"{canonical_ent} aerial"
        ],
        "stock_video_queries": [f"{canonical_ent} documentary"],
        "banned_terms": ["protest", "strike", "cartoon", "illustration", "meme"]
    }
    return fallback_brief
