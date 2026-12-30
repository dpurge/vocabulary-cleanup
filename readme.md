# Clean up vocabulary lists

```sh
python main.py tur-1 --host http://192.168.1.100:11434 --model qwen2.5
python main.py grc-zarembo
```

Export:

```sh
python export.py grc-zarembo/data.json
```
