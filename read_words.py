import csv

filename = "sample.csv"
columns = []  # Column names
rows = []    # Data rows

with open(filename, 'r', encoding="utf-8") as csvfile:
    csvreader = csv.reader(csvfile)  # Reader object
    columns = next(csvreader)  # Read header
    for row in csvreader:     # Read rows
        rows.append(row)

    print("Total no. of rows: %d" % len(rows))  # Row count

print('Field names are: ' + ', '.join(columns))

print('\nFirst 6 rows are:\n')
for index,row in enumerate(rows[:6]):
    print(f"{index+1}.", end=" ")
    for col in row:
        print(f"{col:<10}", end=" ")
    print()
