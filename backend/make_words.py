import csv
from pathlib import Path
import json


ROOT = Path(__file__).resolve().parent.parent
freq_list = ROOT / "data" / "frequency_list_global.csv"
json_name = ROOT / "data" / "jmdict-eng-3.6.2.json"
columns = []  # Column names
rows = []    # Data rows

with open(freq_list, 'r', encoding="utf-8") as csvfile:
    csvreader = csv.reader(csvfile)  # Reader object
    columns = next(csvreader)  # Read header
    for row in csvreader:     # Read rows
        rows.append(row)

    print("Total no. of rows: %d" % csvreader.line_num)  # Row count

print('Field names are: ' + ', '.join(columns))

#print('\nFirst 20 rows are:\n')
#for index,row in enumerate(rows[:20]):
#    print(f"{index+1}.", end=" ")
#    for col in row:
#        print(f"{col:<10}", end=" ")
#    print()

words_dict = {}
by_spelling = {}

with open(json_name, "r", encoding="utf-8") as jsonfile:
    jsondata = json.load(jsonfile)

    #print("Total no. of rows: %d" % len(jsondata["words"]))  # Row count

    for word in jsondata["words"]:
        word_id = word["id"]
        kanji = [k["text"] for k in word["kanji"]]
        readings = [k["text"] for k in word["kana"]] 
        meanings = [sense["gloss"][0]["text"] for sense in word["sense"][:3] if sense["gloss"]]
        partOfSpeech = word["sense"][0]["partOfSpeech"]

        words_dict[word_id] = {
            "kanji": kanji,
            "readings": readings,
            "meanings": meanings,    
            "usually_kana": not kanji or "uk" in word["sense"][0]["misc"],
            "sense_count": len(word["sense"]),
            "part_of_speech": partOfSpeech
        }

        for k in kanji:
            by_spelling.setdefault(k, [])
            by_spelling[k].append(word_id)
        for r in readings:
            by_spelling.setdefault(r, [])
            by_spelling[r].append(word_id)

# Words where the automatic pick was wrong: word -> correct JMdict ID
overrides = {
    "の": "1469800",      # possessive
    "は": "2028920",      # topic particle
    "で": "2028980",      # at, by
    "だ": "2089020",      # to be
    "んだ": "2849387",    # explanatory
    "し": "2086640",      # and
    "お": "2826528",      # polite prefix
    "もの": "1502390",    # thing
    "ああ": "1565440",    # ah!
    "いや": "2857380",    # no
    "なん": "2846738",    # what
    "たち": "1416220",    # plural suffix
    "ところ": "1343100",  # place
    "ほら": "1011710",    # look!
    "くらい": "1154340",  # approximately
    "よし": "2607690",    # alright
    "かも": "2143350",    # might
    "くる": "1547720",    # to come
    "つく": "1495740",    # to be attached
    "とき": "1315840",    # time
    "て": "2654270",      # and (te-form)
    "ほう": "1516930",    # direction, side
    "かい": "2017770",    # question particle
    "じゃん": "2135280",  # isn't it?
    "あら": "1000520",    # oh!
    "いやいや": "1000620",  # no!
    "おお": "2711110",    # oh!
    "とる": "1326980",    # to take
    "むしろ": "1604870",  # rather
    "みる": "1259290",    # to see
    "おう": "2603430",    # aye, yes
    "ちょ": "2845172",    # hey, hold on
}

# Words with no suitable JMdict entry: word -> meaning written by hand
manual = {
    "はずだ": "should be; is expected to be",
    "こうする": "to do it this way",
}

review_file = ROOT / "data" / "review.csv"
final_file = ROOT / "data" / "words.csv"

# utf-8-sig lets Excel show the Japanese text correctly
with open(review_file, 'w', encoding="utf-8", newline="") as revfile,      open(final_file, 'w', encoding="utf-8-sig", newline="") as finfile:
    review = csv.writer(revfile)
    final = csv.writer(finfile)
    review.writerow(["Word", "Rank", "Status", "ID", "Kanji", "Meanings"])
    final.writerow(["Rank", "Word", "Reading", "ID", "Kanji", "Meanings", "Milestone", "Part of Speech"])

 
    seen_ids = set() 
    kept = 0

    for row in rows:
        if kept == 1000: break
        search, form, rank = row[0], row[1], row[2]
        
        milestone = (kept // 100) + 1
        
        if search in manual:
            final.writerow([ rank, search, form, f"manual-{search}", "", manual[search], milestone, ""])
            kept += 1
            continue

        if search in overrides:
            best_id = overrides[search]
        else:
            matches = []

            for word_id in by_spelling.get(search, []):
                word = words_dict[word_id]
                if form in word["readings"] and (search == form or search in word["kanji"]):
                    matches.append((word_id, word))

            if not matches:
                review.writerow([search, rank, "NOT FOUND", "", "", ""])
                final.writerow([rank, search, form, "", "", "", "", ""])
                continue

            matches.sort(key=lambda m: (m[1]["usually_kana"], m[1]["sense_count"]), reverse=True)
            best_id = matches[0][0]

            

            # More than one candidate: write them all out to check by hand
            if len(matches) > 1:
                for i, (word_id, word) in enumerate(matches):
                    status = "PICKED" if i == 0 else "alternative"
                    review.writerow([search, rank, status, word_id, ", ".join(word["kanji"]), "; ".join(word["meanings"])])
        
        if best_id in seen_ids:
            continue
        else:
            seen_ids.add(best_id)
        
        kept += 1

        best = words_dict[best_id]
        final.writerow([rank, search, form, best_id, ", ".join(best["kanji"]), "; ".join(dict.fromkeys(best["meanings"])), milestone, ", ".join(best["part_of_speech"])])

print(f"Final word list written to {final_file}")

