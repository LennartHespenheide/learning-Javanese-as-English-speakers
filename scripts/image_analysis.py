#!/usr/bin/env python3
"""Merge the manual visual review of the 71 course photos into data/image_inventory.json.

The review was done image by image (Claude, 2026-11-26). Recommendation values:
  reference   authentic Indonesian/Javanese content: keep, and use as a reference for regeneration
  regenerate  right idea, poor/foreign image: generate a new Javanese-context image
  update      factually outdated (e.g. pre-2016 rupiah notes): replace with current material
  drop        unsuitable (private people, sensitive scene, culturally wrong); do not reuse
Usage: python3 -I scripts/image_analysis.py <output root>
"""
import json, os, sys

REVIEW = {
 # id-suffix: (description, authentic_indonesia, recommendation, note)
 "L01-80f69969c103": ("Large modern hotel tower with palm trees", "unclear", "regenerate", "Generic hotel; low resolution."),
 "L01-ab25e1289ebe": ("Glass hotel tower at dusk", "unclear", "regenerate", "Generic city hotel."),
 "L01-ab31309b6bea": ("Resort garden with Balinese-style pavilion, hotel behind", "yes (Bali style)", "reference", "Balinese, not Javanese; label accordingly."),
 "L01-c9d816508c36": ("Map of Indonesia with tourist cities marked", "yes", "regenerate", "Rebuild as a clean vector map (Java focus)."),
 "L01-fcd8a0a82b2a": ("High-rise hotel with colonial-style gate", "unclear", "regenerate", "Generic."),
 "L02-0f8df886cfd7": ("Illustration: couple in Javanese dress (beskap, kebaya, batik) before a tiled-roof house", "yes (Javanese)", "reference", "Good style reference for illustrations of Javanese dress."),
 "L02-6f23604e3181": ("Traditional joglo house with tiered roof", "yes (Central Java)", "reference", "Key reference for 'griya' / Javanese house."),
 "L02-a1e34bf75cc4": ("Minangkabau rumah gadang with horn-shaped roofs", "yes (West Sumatra)", "reference", "Caption says Sumatra: correct. Not Javanese."),
 "L02-b9ee77dd4911": ("Illustration: couple in Betawi/coastal dress before a small house", "yes", "reference", "Illustration style reference."),
 "L04-1056f0d9ef1c": ("Students writing at a table in a Western classroom", "no", "regenerate", "US stock photo; regenerate in Indonesian school setting (uniforms)."),
 "L04-4197ae7d4cd8": ("Elderly woman watching CRT TV in a British living room", "no", "regenerate", "Western stock; outdated TV."),
 "L05-474372881db3": ("Smiling multi-generation family, stock photo", "no", "regenerate", "Not Indonesian."),
 "L05-54a7ef60f8eb": ("Family standing in front of a wooden shack", "no (likely Latin America)", "drop", "Identifiable private individuals; wrong region."),
 "L05-785abb5d1e91": ("Family at the seaside at sunset, stock photo", "no", "regenerate", ""),
 "L05-8c10b7c53826": ("Private family snapshot on a sofa", "unclear", "drop", "Identifiable private individuals; do not republish."),
 "L05-c904fb6343c4": ("Large family group on a house porch with dog", "unclear (US setting)", "drop", "Private snapshot; do not republish."),
 "L05-d893d567b46a": ("Extended family posed in a living room", "possibly", "drop", "Private snapshot; do not republish."),
 "L05-da1c75d4da4a": ("Western family birthday party", "no", "regenerate", "Use Javanese family gathering instead."),
 "L06-82c1be8b115e": ("Street scene with police officer in front of a London pub", "no", "regenerate", "Around-town scene should be a Javanese city street."),
 "L07-3fbbb622409e": ("Clip-art supermarket checkout", "no", "regenerate", "Dated clip art; replace with pasar / minimarket."),
 "L07-d65209383f7e": ("Indonesian banknotes, 1999-2004 series", "yes", "update", "Outdated; current notes are the 2016/2022 series."),
 "L07-fdaf0600003b": ("Indonesian coins, old and new series (labelled)", "yes", "update", "Outdated; contains text labels."),
 "L07-fed2e0bd355f": ("Rp 5,000 note, front and back (old series)", "yes", "update", "Outdated series."),
 "L08-08a6c4d0a9a5": ("Fruit stall at night with pyramids of fruit", "probably", "reference", "Market/warung atmosphere; low resolution."),
 "L08-25ab8d8e6a58": ("Upscale Western-style restaurant interior", "no", "regenerate", "Prefer warung / rumah makan."),
 "L08-3b89a9ed19bb": ("Sate (satay) with peanut sauce, lontong garnish", "yes", "reference", "Good food reference."),
 "L08-5b00397735f3": ("Chinese restaurant interior with lantern ceiling", "unclear", "regenerate", ""),
 "L08-7cb06df62e27": ("Row of fruit juices / es drinks", "probably", "reference", "Could illustrate 'es jeruk', 'jus'."),
 "L08-cfee6b8b3997": ("Hotel restaurant dining room", "unclear", "regenerate", ""),
 "L09-16440292be01": ("Formal reception, guests in gowns and suits", "unclear", "drop", "Identifiable people; unclear context."),
 "L09-266fa0d9cc0f": ("Javanese bride and groom in traditional wedding dress with flower girls", "yes (Javanese)", "reference", "Strong cultural reference; identifiable people, so regenerate rather than republish."),
 "L09-2e889e92bc23": ("Borobudur temple", "yes (Central Java)", "reference", "Low resolution; good regeneration reference."),
 "L09-53a168b8f210": ("GPdI Pentecostal church facade (dated photo, 2003)", "yes", "reference", "Religious diversity topic."),
 "L09-5953456ab0d2": ("Istiqlal Mosque, Jakarta", "yes", "reference", "Duplicate of img-gen-f0dcc18b6176."),
 "L09-ee7957f9c454": ("Balinese temple split gate with procession", "yes (Bali)", "reference", "Balinese, not Javanese."),
 "L09-f8c6e59ec3db": ("Javanese wedding couple (Solo/Yogya paes style)", "yes (Javanese)", "reference", "Identifiable people; use as style reference only."),
 "L11-3d2631e02b29": ("Small blond child on a sandy beach", "no", "drop", "Private child photo; not Indonesian."),
 "L11-98218f36f7e3": ("Snow-covered field with fence", "no", "regenerate", "No snow in Java; replace with rainy season / dry season scenes."),
 "L11-b86e151bddd0": ("Flooded road with 'ROAD CLOSED' sign", "no", "regenerate", "Use banjir in a Javanese town; near-duplicate of next."),
 "L11-e0eed6e9384b": ("Flooded road with 'ROAD CLOSED' sign", "no", "drop", "Near-duplicate of L11-b86e151bddd0."),
 "L13-5856f1b8d6f2": ("Motorbikes and becak in city traffic", "probably (SE Asia)", "reference", "Motorbike traffic is right for Java."),
 "L13-c68bb1084c09": ("Man with bicycles in a Western suburb", "no", "regenerate", ""),
 "L13-e8a2ab00e045": ("Vintage US gasoline pump", "no", "regenerate", "Replace with Pertamina station."),
 "L14-26e68fdb88cd": ("Soldier at a border checkpoint with trucks", "no (likely Balkans)", "drop", "Wrong region; security context."),
 "L14-3aaf86ea1840": ("Passengers at a light-rail platform", "no (likely Kuala Lumpur)", "regenerate", "Use KRL / MRT Jakarta or KAI train."),
 "L15-1d01e22a1527": ("SMU Negeri 1 school building with flag", "yes", "reference", "Authentic Indonesian school."),
 "L16-0f6fb1080244": ("Slot machine showing 777", "no", "drop", "Gambling is illegal in Indonesia; culturally unsuitable."),
 "L16-866ce92f5ff3": ("Swimmer in a pool", "no", "regenerate", ""),
 "L16-9a18091a9c92": ("Doubles tennis on a court", "no", "regenerate", "Badminton is the more fitting sport for Indonesia."),
 "L16-ee3840104958": ("Men playing football on grass", "no", "regenerate", "Football fits; regenerate in a Javanese village field."),
 "L16-efdae49ab969": ("Public swimming pool with people", "unclear", "regenerate", ""),
 "L18-67be4d22bd69": ("Political map of Indonesia and neighbours", "yes", "regenerate", "Rebuild as vector map."),
 "L19-149137c52ca1": ("Man in Yemeni dress with two children, Arabic sign", "no (Yemen)", "drop", "Wrong country; identifiable people."),
 "L19-9012cbde5e98": ("Soldier in training running with rifle", "no (US)", "regenerate", "Only if military track is kept."),
 "L19-ee9aa1c04ac6": ("Soldier searching a man at a checkpoint", "no (Middle East)", "drop", "Sensitive and wrong context."),
 "L20-2d2dce312265": ("Indonesian regional hospital (RSUD) building", "yes", "reference", ""),
 "L20-40204b01d5e8": ("Blood-pressure cuff on ECG paper", "neutral", "regenerate", "Generic; fine to regenerate as icon-style image."),
 "L20-8f4cea33e351": ("Pills, bandage roll and syringe", "neutral", "regenerate", ""),
 "gen-0a7c49630464": ("Gamelan ensemble (gongs, saron, bonang)", "yes (Javanese)", "reference", "Excellent cultural reference."),
 "gen-262f4319f85d": ("Sate skewers on a grill", "yes", "reference", ""),
 "gen-37496722cb13": ("Lake with Minangkabau house and mountains (Lake Maninjau)", "yes (West Sumatra)", "reference", "Not Java."),
 "gen-743d5ee62eb3": ("Garuda Pancasila national emblem", "yes", "reference", "Official emblem: reproduce accurately, do not AI-generate."),
 "gen-7e3abc763526": ("Ikat textile with human figure (Sumba)", "yes (Sumba)", "reference", "Not Javanese; batik is the Javanese counterpart."),
 "gen-9152a4b1c6a2": ("Gado-gado / pecel vegetables with peanut sauce", "yes", "reference", "Javanese dish."),
 "gen-a5504dbbb3ed": ("Javanese batik cloths (parang, kawung-type motifs)", "yes (Javanese)", "reference", "Key reference for design palette."),
 "gen-a94c3ca83f4c": ("Balinese temple with meru tower", "yes (Bali)", "reference", ""),
 "gen-adc379f35134": ("Wayang kulit shadow puppets against light", "yes (Javanese)", "reference", "Excellent; possible visual motif for the brand."),
 "gen-d11409565a68": ("CIA World Factbook map of Indonesia", "yes", "regenerate", "Public-domain map; rebuild as vector."),
 "gen-e55dd7f939d4": ("Balinese Topeng/Barong dancer", "yes (Bali)", "reference", "Not Javanese."),
 "gen-ea06dd69c900": ("Indonesian banknotes, 1999-2004 series", "yes", "update", "Duplicate of L07-d65209383f7e; outdated."),
 "gen-f0dcc18b6176": ("Istiqlal Mosque, Jakarta", "yes", "reference", ""),
}

out = os.path.abspath(sys.argv[1])
path = os.path.join(out, "data", "image_inventory.json")
inv = json.load(open(path))
hit = 0
for e in inv:
    key = (e.get("id") or "")[4:]
    if key in REVIEW:
        d, auth, rec, note = REVIEW[key]
        e["review"] = {"description": d, "authentic_indonesia": auth, "recommendation": rec, "note": note,
                       "reviewer": "claude-visual-review-2026-11-26"}
        hit += 1
json.dump(inv, open(path, "w"), ensure_ascii=False, indent=1)
from collections import Counter
print("reviewed:", hit, "of", sum(1 for e in inv if e.get("tier") == "photo"))
print(Counter(v[2] for v in REVIEW.values()))
