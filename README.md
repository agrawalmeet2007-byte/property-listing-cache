# Property desk

Property desk demonstrates how a rental and resale agency can reuse frequent reads and show a new asking price as soon as a broker saves it. It runs locally on 30,000 synthetic listings across five Indian cities. SQLite stores the records and one Python process manages a bounded in-memory cache.

**Submission** — [Design and architecture diagram](DESIGN.md) · [k6 results](docs/RESULTS.md) · [Test evidence](docs/tests.txt)

## Run on Windows

1. Install Python 3.11 or newer and Git. In desktop VS Code press **Ctrl+Shift+P**, select **Git: Clone** and paste `https://github.com/agrawalmeet2007-byte/property-listing-cache.git`.
2. Choose a parent folder and open the clone. The Explorer should show **app.py**, **cache.py** and **listings.py** together. The clone connects to GitHub as origin.
3. Press **Ctrl+Shift+B** to start. Alternatively double-click **start-demo.cmd** inside the extracted project folder. The app creates **properties.sqlite3** automatically and opens [the local site](http://127.0.0.1:8095/).
4. Click **Refresh listings** to see three hits. Enter **14000** in the price field and click **Save price**. Check the starting price, property details and first row. Refresh again to confirm the new values are cached.
5. Use **Ctrl+C** in the terminal to stop. Run **Tasks: Run Test Task** or use the commands below. For debugging, open **Property-Desk.code-workspace**, install the suggested Python extensions and press **F5**.

```powershell
py app.py
py -m unittest -v
```

Run commands separately. On Linux and macOS use python3 in place of py. The app and tests use the standard library. If the port is busy, use `py app.py --port 8096`. The demo keeps edits across restarts. Use a new file name such as `py app.py --db practice.sqlite3` for a fresh copy.

## Review materials

- [Code walkthrough, API examples and rollback](docs/GUIDE.md)
- [Demo recording and screenshot](https://github.com/agrawalmeet2007-byte/property-listing-cache/releases/tag/demo-v1)
- [Design review PDF](docs/design-review.pdf) and [test report screenshot](docs/passing-tests.png)
- [Daily worksheet](docs/WORKSHEET.md) and [completion note](docs/SUBMISSION.md)

The sample service assumes all writes pass through the same server process. Its in-memory cache is private to that process. A shared agency deployment would require coordination across workers.
