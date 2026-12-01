import json

data = json.load(open("data/reddit/user_data_36.json", encoding="utf-8"))
print(type(data), len(data))
json.dump(data[:20], open("data/reddit/user_data_20.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)