import json

# Open and read the JSON file
with open("Beige_Books.json", "r") as file:
    data = json.load(file)
print(data["releases"][0]["national_summary"]["Overall Economic Activity"])

