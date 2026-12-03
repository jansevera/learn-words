import csv
from pathlib import Path
import json


ROOT = Path(__file__).resolve().parent
filename = ROOT / "data" / "frequency_list_global.csv"
json_name = ROOT / "data" / "jmdict-eng-3.6.2.json"
columns = []  # Column names
rows = []    # Data rows

with open(filename, 'r', encoding="utf-8") as csvfile:
    csvreader = csv.reader(csvfile)  # Reader object
    columns = next(csvreader)  # Read header
    for row in csvreader:     # Read rows
        rows.append(row)

    print("Total no. of rows: %d" % csvreader.line_num)  # Row count

print('Field names are: ' + ', '.join(columns))

print('\nFirst 20 rows are:\n')
for index,row in enumerate(rows[:20]):
    print(f"{index+1}.", end=" ")
    for col in row:
        print(f"{col:<10}", end=" ")
    print()


with open(json_name, "r", encoding="utf-8") as jsonfile:
    jsondata = json.load(jsonfile)

    print("Total no. of rows: %d" % len(jsondata["words"]))  # Row count

    target = "食べる"

    for word in jsondata["words"]:

        if any(k["text"] == target for k in word["kanji"]):
            readings = [k["text"] for k in word["kana"]] 
            meanings = [g["text"] for sense in word["sense"] for g in sense["gloss"]]

            word_id = word["id"]
        
        # Extract the first kana text and first English definition
        #kana = word["kana"][0]["text"] if word["kana"] else "N/A"
        #meaning = word["sense"][0]["gloss"][0]["text"]
        
            print(f"ID: {word_id} | Kana: {readings} | Meaning: {meanings}")

