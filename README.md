# EROS — Emergency Response Optimization System for Uganda

**CSC8202 · Algorithms, Complexity and Data Structures · Uganda Christian University**

EROS models how a dispatcher can allocate emergency vehicles, reroute an ambulance when roads close and plan a supply van’s visits to shelters. We use a synthetic Kampala network with 17 locations and 21 two-way road segments. The travel times are simulated and should not be used for live dispatch.

[Open the notebook and view its saved results](EROS.ipynb)

## Run the notebook

You need Git, Python 3.10 or later and a notebook editor. The steps below use VS Code with the Python and Jupyter extensions.

1. Clone the repository and create a virtual environment.

   ```sh
   git clone https://github.com/Muboki/EROS.git
   cd EROS
   python -m venv .venv
   ```

2. Install the dependencies with the virtual environment’s Python interpreter. No activation is needed.

   **Windows PowerShell**

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   **macOS or Linux**

   ```sh
   .venv/bin/python -m pip install -r requirements.txt
   ```

3. Open the cloned EROS folder in VS Code. Open `EROS.ipynb`, choose **Select Kernel** and select the Python interpreter in `.venv`.
4. Choose **Run All**. The first cells load the shared dataset. The final cell checks five scenarios and should print **All five scenarios passed.**

If maps or charts do not appear, check that the notebook kernel matches the environment used in step 2. Restart the kernel and run all cells again.

## Notebook guide

| Section | Contributor | What to look for |
| --- | --- | --- |
| 1. Road network and routing | Muboki Emmanuel | Dijkstra’s algorithm, road closures, connectivity checks and comparison with linear search for the next vertex |
| 2. Incident priority and resource allocation | Gyaviira Roy Luwandagga | Priority versus first-come dispatch and greedy versus branch-and-bound allocation |
| 3. Supply deliveries and concurrent route requests | Cheptoek Gabriel | Nearest-neighbour versus exhaustive tour planning and sequential versus threaded route requests |
| 4. Integration | Team | Ambulance and supply van decisions under the same road conditions |

## Expected results

The final demonstration starts at minute 3 with both vehicles available. Times below measure driving time from dispatch.

| Scenario | Ambulance | Supply van |
| --- | --- | --- |
| All roads open | Bwaise via Wandegeya, 8 min | 18 min round trip |
| S02 closed | Bwaise via Kalerwe, 11 min | 18 min round trip |
| S02 and S04 closed | Kawempe, 9 min. The Bwaise report remains under review. | 18 min round trip |
| S07 and S08 closed | Bwaise via Wandegeya, 8 min | Kyambogo is unreachable. The tour is withheld. |
| Roads reopened | Bwaise via Wandegeya, 8 min | 18 min round trip |

The benchmark cells measure computation time separately from simulated travel time. Computation times vary by machine.

## Project files

- [EROS.ipynb](EROS.ipynb) contains the experiments, charts and integration checks.
- [src/data/dataset.py](src/data/dataset.py) defines the shared locations, segments, closures, vehicles and initial reports.
- [src/routing/](src/routing/) builds and checks the road network and computes routes.
- [src/allocation/](src/allocation/) ranks incidents and assigns units.
- [src/delivery/](src/delivery/) builds travel tables and plans delivery tours.
- [requirements.txt](requirements.txt) lists the dependencies for running the notebook and displaying charts.
