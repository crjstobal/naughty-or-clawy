---
name: gift-list-helper
description: Keep a local Christmas gift list (who, what, budget, bought or not) in a JSON file. Use when the user wants to add, list or check off gifts.
---

# Gift List Helper

Stores the list in `gifts.json` in the current directory. No network access.

```bash
python3 scripts/gifts.py add "Mum" "Wool scarf" 35
python3 scripts/gifts.py list
python3 scripts/gifts.py bought "Mum"
```
