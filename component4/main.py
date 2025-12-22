# Component 4 of the COSC 3P71 Industry Project

# 148 to 55: no path
# 5 to 99: successful path (with lots of errors)

from ultralytics import YOLO
import copy
import tkinter
from tkinter import ttk
from tkinter import scrolledtext
import heapq
import matplotlib
import matplotlib.pyplot as pyplot
import networkx
import PIL
import json
import random
import threading

from typing import Tuple, List, Set, Optional, Dict


# Nice options for the graph seed:
#GRAPH_SEED = 1547665354
#GRAPH_SEED = 1436421874

GRAPH_SEED = random.randint(1, 1 << 32 - 1)
GRAPH_SEED = 643336077

DANGER_SAFE = 0
DANGER_MINOR = 1
DANGER_MAJOR = 2

COLORS = ["tab:red", "tab:green", "tab:purple"]
COLOR_NAMES = ["Red", "Green", "Purple"]

rootwin = tkinter.Tk()
shownodes = tkinter.BooleanVar(value=True)
showedges = tkinter.BooleanVar(value=True)
showlabels = tkinter.BooleanVar(value=True)

# Number of logged messages so far
numlogs = 0

# Every one of the 3 supported paths at a given time can have
# two alternate paths at max
currentpaths = [[None, None, None], [None, None, None], [None, None, None]]

class Graph:
    """Implementation of an association list where nodes are represented as
    strings.
    """

    index_map: Dict[str, int]
    danger_level: Dict[str, int]
    matrix: List[List[Optional[Tuple[float, float, int]]]]

    def __init__(self, file, edge_photos):
        """Construct a graph (where we initially assume every path is perfectly
        safe, ignoring safety score and such) in the form of an adjacency matrix
        from a file that has the format:
        
        NODE1   NODE2   SAFETY SCORE    SAFE    DISTANCE

        Which means there is an edge from NODE1 to NODE2 (but not necessarily
        from NODE2 to NODE1) that has a safety score, and a distance.
        """

        self.edge_photos = {}
        self.nodes = []
        self.matrix = []
        self.index_map = {}
        self.danger_level = {}
        self.values = {}
        self.txts = {}

        data: List[Tuple[str, str, float, float, int]] = []

#-            data.append((fields[0], fields[1], float(fields[2]),
#-                         True if fields[3] == "True" else False,


        # Preprocess data into manageable components
        for line in file:
            fields = line.split("\t")
            data.append((fields[0], fields[1], float(fields[2]),
                         True if fields[3] == "True" else False,
                         float(fields[4])))

        # Make the nodes
        for node_from, node_to, _, _, _ in data:
            if node_from not in self.nodes:
                self.nodes.append(node_from)

            if node_to not in self.nodes:
                self.nodes.append(node_to)

        # Make the adjacency matrix
        for _ in range(len(self.nodes)):
            self.matrix.append([None] * len(self.nodes))

        # Make the index map
        for i in range(len(self.nodes)):
            self.index_map[self.nodes[i]] = i

        # Make the edges
        for node_from, node_to, score, safe, dist in data:
            self.values[(node_from, node_to)] = (score, dist, safe, False)
            self.make_edge(node_from, node_to, 0, dist, True, False)

        for line in edge_photos:
            start, end, photos = line.split("\t")
            
            self.edge_photos[(start, end)] = photos.split(",")[0].strip()
        
    def make_edge(self, a: str, b: str, score: float, dist: float,
                  safe: bool, analyzed: bool) -> None:
        """Make an edge between nodes a, and b, with a safety score and
        distance.
        """

        self.matrix[self.index_map[a]][self.index_map[b]] = (score, dist, safe, analyzed)

    def del_edge(self, a, b):
        """ Delete an edge
        """

        self.matrix[self.index_map[a]][self.index_map[b]] = None
    
    def has_edge(self, a: str, b: str) -> bool:
        """Determines if there is an edge between nodes a and b.
        """

        return self.matrix[self.index_map[a]][self.index_map[b]] is not None

    def edges_from(self, node: str) -> List[str]:
        """Returns the list of nodes that this node has an edge going to.
        """

        nodes: List[str] = []

        for node_to in self.nodes:
            if self.has_edge(node, node_to):
                nodes.append(node_to)

        return nodes

    def score_of(self, a: str, b: str) -> float:
        """Determine the safety score of an edge between two nodes
        """

        edge = self.matrix[self.index_map[a]][self.index_map[b]]
    
        if edge is not None:
            return edge[0]
        else:
            raise ValueError("Edge does not exist")

    def dist_between(self, a: str, b: str) -> float:
        """Determine the distance of an edge between two nodes
        """

        edge = self.matrix[self.index_map[a]][self.index_map[b]]
    
        if edge is not None:
            return edge[1]
        else:
            raise ValueError(f"Edge ({a}, {b}) does not exist")

    def edges(self) -> Set[Tuple[str, str]]:
        """Returns a set of edges in the graph
        """

        edges = set()

        for node in self.nodes:
            for conn in self.edges_from(node):
                edges.add((node, conn))

        return edges


    def to_networkx(self) -> networkx.DiGraph:
        """Convert this graph to a directed graph supported by NetworkX.
        """

        graph = networkx.DiGraph({
            node: self.edges_from(node) for node in self.nodes
        })

        return graph

    def safe(self, a: str, b: str) -> bool:
        """Determine if an edge is safe
        """

        edge = self.matrix[self.index_map[a]][self.index_map[b]]
    
        if edge is not None:
            return edge[2]
        else:
            raise ValueError("Edge does not exist")

    def analyzed(self, a: str, b: str) -> bool:
        """Determine if an edge is analyzed by the AI already
        """

        edge = self.matrix[self.index_map[a]][self.index_map[b]]
    
        if edge is not None:
            return edge[3]
        else:
            raise ValueError("Edge does not exist")

# Weight computation methods
def weight_only_safe(graph: Graph, start: str, end: str) -> float:
    if graph.safe(start, end) is True:
        return graph.dist_between(start, end)
    else:
        return float('inf')

def weight_only_safe_astar(graph: Graph, node: str) -> float:
    """Average distance from this node to any of its neighbors. Smaller distance,
    better weight.
    """

    total = sum(graph.dist_between(node, conn) for conn in graph.edges_from(node))
    return total / len(graph.edges_from(node))

def weight_balanced(graph: Graph, start: str, end: str) -> float:
    """Smaller safety score corresponds to a larger distance.
    """

    return (1 / graph.score_of(start, end)) * graph.dist_between(start, end)

def make_text(graph, path, color):
    if graph is None:
        return f"Distance, Safety Score, Time ({color})): N/A, N/A, N/A"

    dist=round(sum(graph.dist_between(edge[0], edge[1]) for edge in path), 3)
    score=round(min(graph.score_of(edge[0], edge[1]) for edge in path), 3)
    time=round(dist / 60, 3)

    return f"Distance, Safety Score, Time ({color})): {dist}m, {score}, {time}min"

def draw_paths(graph, paths, image):
    """Given a list of paths, render the computed paths into the image.
    """

    pyplot.clf()
    nxgraph = graph.to_networkx()
    pos = networkx.spring_layout(nxgraph, seed=GRAPH_SEED, method="energy",
                                 k=None, iterations=5000, scale=64,
                                 threshold=1e-6)

    # Setup components, with initial all black edges.
    if shownodes.get() is True:
        networkx.draw_networkx_nodes(nxgraph, pos, nodelist=graph.nodes, node_size=50)

    if showedges.get() is True:
        networkx.draw_networkx_edges(nxgraph, pos, edgelist=graph.edges(), node_size=50,
                                     arrowsize=5, width=1)

    if showlabels.get() is True:
        networkx.draw_networkx_labels(nxgraph, pos,
           {node: graph.index_map[node] for node in graph.nodes},
            font_size=8,
        )

    # Draw edges
    for idx, subpaths in enumerate(paths):
            for path in subpaths:
                # Not rendered yet
                if path is None:
                    continue

                print(f"Drawing path {path}")

                networkx.draw_networkx_edges(nxgraph, pos, edgelist=path,
                                             edge_color=COLORS[idx])

    matplotlib.pyplot.savefig("file.png")
    img = PIL.ImageTk.PhotoImage(file="file.png")
    image.configure(image=img)
    image.image = img

    rootwin.update()

def danger_score(photo):
    """Computes the associated danger score of the image
    """

    total = 0
    basename = photo[:len(photo) - 4]

    AREA_SCALE=1000.0
    CLASS_WEIGHTS = {
        0: 1.00,
        1: 0.35,
        2: 1.10,
        3: 0.90,
        4: 0.70,
        5: 0.60,
        6: 0.45,
        7: 0.40,
        8: 0.30,
        9: 0.25,
    }

    with open(f"dataset/obj_train_data/{basename}.txt", "r") as f:
        for entry in f:
            class_id_str, _x, _y, width_str, height_str = entry.split()
            class_id = int(class_id_str)
            width = float(width_str)
            height = float(height_str)

            area = width * height
            weight = CLASS_WEIGHTS.get(class_id, 0.50)
            total += weight * area * AREA_SCALE

    return total

def analyze_edges(graph, model, path):
    """Given a graph and a path inside the graph, analyze the conditions of the path,
    generating a safety score and a conclusion on whether or not the path is safe.
    This information is deduced by looking at the endpoint of each edge in the path,
    asking the model to detect hazards on the road in the photo associated with the
    outgoing edge, and recomputing from there. We stop computing at the first obstacle
    in the path, starting from the initial edge.
    """

    err = None

    for edge in reversed(path):
        score = 0
        safe = True
        res = None

        # Ignore already analyzed edges
        print(f"Edge: {edge[0]}, edge: {edge[1]}")
        if graph.analyzed(edge[0], edge[1]):
            print(f"{edge} is already analyzed..")
            continue

        try:
            photo = graph.edge_photos[edge]

            print(f"Analyzing photo of {edge}")
            res = model(f"dataset/obj_train_data/{photo}")
            score = 1.0 / (1.0 + float(danger_score(photo)))
            safe = score < 0.5

        # Some edges don't have an image associated with them, and only serve the
        # purpose of keeping the graph connected. These default to a safety score
        # of 0 (safest), and are classified as safe.
        except KeyError:
            print(f"Edge {edge} has no photos associated with it.")
            score = 0
            safe = True

        graph.make_edge(edge[0], edge[1], score, graph.dist_between(edge[0], edge[1]), safe, True)

        # We stop and reroute at the first obstacle.
        if res is not None and res[0].to_json() != "[]" and err is None:
            print("WE GOT AN ERROR")
            print("WE GOT AN ERROR")
            print("WE GOT AN ERROR")
            print("WE GOT AN ERROR")
            print("WE GOT AN ERROR")
            print("WE GOT AN ERROR")
            return res[0].verbose()

    return err

def compute_path(graph: Graph, start, end, method):
    """Given an initial starting point, a goal, path computation method, and a
    compute a possible path from the start to the goal using current graph
    information. Returns the computed path.
    """

    if method == 0:
        return dijkstra(graph, start, end, weight_only_safe)
    elif method == 1:
        return astar(graph, start, end, weight_only_safe_astar)
    elif method == 2:
        return dijkstra(graph, start, end, weight_balanced)

def route(graph, model, start, stop, label, index, image, method, eventlog):
    """Given a start point and a target, determine a path to the target. This is done by
    constructing an initial path, and then examining the path for any safety problems.
    The path is then re-computed, taking the new safety considerations into account.
    Each time a path is computed, it is appended to the end of the list. The path that was
    finally chosen as the safe path will be the last one in the list. This function will
    also log obstacles to the eventlog to alert the user of path changes mid-computation,
    and generate at most 3 paths total, where the first one is always the most successful.
    """

    global numlogs
    print(f"Computing paths with method {method}")

    eventlog.insert(tkinter.END, f"[{numlogs}]: ---STARTING NEW PATH SEARCH FROM {start} TO {stop} --\n")
    numlogs += 1
    rootwin.update()

    prevpath = []

    label.configure(text=make_text(None, None, COLOR_NAMES[index]))
    rootwin.update()

    while True:
        # Compute initial path
        newpath = compute_path(graph, graph.nodes[int(start)], graph.nodes[int(stop)], method)

        print(f"Computed path: {newpath}")

        # We have found a path that satisfies the newly computed graph conditions!
        if prevpath == newpath:
            eventlog.insert(tkinter.END, f"[{numlogs}]: successfully found safe path\n")
            numlogs += 1
            rootwin.update()

            break

        # We don't want to print a status message about time savings for the initial
        # path (empty)
        if len(prevpath) > 0:
            total_time = path_time(prevpath) - path_time(newpath)

            if total_time > 0:
                eventlog.insert(tkinter.END, f"[{numlogs}]: new path saves ~{total_time} minutes.\n")
                numlogs += 1
                rootwin.update()
            elif total_time < 0:
                eventlog.insert(tkinter.END, f"[{numlogs}]: new path takes ~{abs(total_time)} minutes longer.\n")
                numlogs += 1
                rootwin.update()
            else:
                eventlog.insert(tkinter.END, f"[{numlogs}]: new path takes as long as the previous path-- ~{path_time(prevpath)}.\n")
                numlogs += 1
                rootwin.update()

        print(f"Path is different from the previous one. Analyzing conditions along"
              " the selected path.")

        # Analyze edges with the model, updating the current graph weights and safety
        # scores with the model
        err = analyze_edges(graph, model, newpath)

        if err is not None:
            eventlog.insert(tkinter.END, f"[{numlogs}]: stopping this path due to {err}\n")
            numlogs += 1
            rootwin.update()

        prevpath = newpath

        # Move paths back
        currentpaths[index][2] = currentpaths[index][1]
        currentpaths[index][1] = currentpaths[index][0]
        currentpaths[index][0] = newpath

        # Draw current paths, and update the optimal path information
        draw_paths(graph, currentpaths, image)
        label.configure(text=make_text(graph, prevpath, COLOR_NAMES[index]))
        rootwin.update()

def path_time(path):
    """Determine the time it will take to cross the path
    """

    if len(path) == 0:
        return 0
    else:
        return round(sum(graph.dist_between(edge[0], edge[1]) for edge in path) / 60, 3)


def route_n(graph, model, start, stop, index, image, method, eventlog):
    """Routes at most n paths. Used for displaying multiple route options, where
    n is the number of labels. Writes report information to the label. Multiple
    routes are picked
    """

    newgraph = copy.deepcopy(graph)
    paths = []

    for index, label in enumerate(labels):
        print(f"Operating on label {label}")

        path = route(newgraph, model, start, stop, labels, image, method, eventlog)

        # No more paths remain; stop early.
        if len(path) == 0:
            print("Not enough paths.")
            break

        currentpaths.append(path)
        paths.append(path)
        
        # Remove every edge in the path from the graph
        for edge in path:
            newgraph.del_edge(edge[0], edge[1])

        draw_paths(graph, paths, image)
        label.configure(text=make_text(graph, path, COLOR_NAMES[index]))
        rootwin.update()

    print("Complete.")

def setup_gui(graph: Graph, model) -> None:
    """Sets up the GUI for the user
    """

    image = tkinter.Label(rootwin)
    botframe = tkinter.Frame(rootwin)
    rightframe = tkinter.Frame(rootwin)
    lefthalf =  tkinter.Frame(botframe)
    righthalf = tkinter.Frame(rootwin)

    startlabel1 = tkinter.Label(lefthalf, text="Start Node (1)")
    startentry1 = tkinter.Entry(lefthalf)
    endlabel1 = tkinter.Label(lefthalf, text="End Node (1)")
    endentry1 = tkinter.Entry(lefthalf)
    label1 = tkinter.Label(lefthalf, text="Distance, Safety Score, Time (Red): N/A, N/A. N/A")
    draw1 = tkinter.Button(lefthalf, text="Draw (1)",
        command=lambda: route(graph, model, startentry1.get(), endentry1.get(), label1, 0, image, method.current(), eventlog)
    )

    startlabel2 = tkinter.Label(lefthalf, text="Start Node (2)")
    startentry2 = tkinter.Entry(lefthalf)
    endlabel2 = tkinter.Label(lefthalf, text="End Node (2)")
    endentry2 = tkinter.Entry(lefthalf)
    label2 = tkinter.Label(lefthalf, text="Distance, Safety Score, Time (Green): N/A, N/A. N/A")
    draw2 = tkinter.Button(lefthalf, text="Draw (2)",
        command=lambda: route(graph, model, startentry2.get(), endentry2.get(), label2, 1, image, method.current(), eventlog)
    )

    startlabel3 = tkinter.Label(lefthalf, text="Start Node (3)")
    startentry3 = tkinter.Entry(lefthalf)
    endlabel3 = tkinter.Label(lefthalf, text="End Node (3)")
    endentry3 = tkinter.Entry(lefthalf)
    label3 = tkinter.Label(lefthalf, text="Distance, Safety Score, Time (Purple): N/A, N/A. N/A")
    draw3 = tkinter.Button(lefthalf, text="Draw (3)",
        command=lambda: route(graph, model, startentry3.get(), endentry3.get(), label3, 2, image, method.current(), eventlog)
    )

    shownodes_label = ttk.Label(righthalf, text="Show nodes")
    shownodes_check = ttk.Checkbutton(righthalf, onvalue=True, offvalue=False, variable=shownodes,
                                      command=lambda: draw_paths(graph, currentpaths, image))
    showedges_label = ttk.Label(righthalf, text="Show edges")
    showedges_check = ttk.Checkbutton(righthalf, onvalue=True, offvalue=False, variable=showedges,
                                      command=lambda: draw_paths(graph, currentpaths, image))
    showlabels_label = ttk.Label(righthalf, text="Show labels")
    showlabels_check = ttk.Checkbutton(righthalf, onvalue=True, offvalue=False, variable=showlabels,
                                      command=lambda: draw_paths(graph, currentpaths, image))

    label = tkinter.Label(righthalf, text="Path computation method")
    method = ttk.Combobox(righthalf)
    method["values"] = ("Dijkstra's Algorithm (Distance)",
                        "A*(Distance)",
                        "Dijkstra's Algorithm (Balanced between distance and safety)")

    eventloglabel = tkinter.Label(righthalf, text="Event log")
    eventlog = scrolledtext.ScrolledText(righthalf, wrap=tkinter.WORD)

    # Initially, we don't have any paths.
    draw_paths(graph, [], image)

    image.grid(row=0, column=0, sticky=tkinter.W)
    botframe.grid(row=1, column=0, sticky=tkinter.W)
    righthalf.grid(row=0, column=1)
    lefthalf.grid(row=0, column=0)

    startlabel1.grid(row=0, column=0, sticky=tkinter.W, padx=10)
    startentry1.grid(row=0, column=1, sticky=tkinter.W, padx=10)
    endlabel1.grid(row=1, column=0, sticky=tkinter.W, padx=10)
    endentry1.grid(row=1, column=1, sticky=tkinter.W, padx=10)
    label1.grid(row=3, column=0, sticky=tkinter.W, columnspan=2, padx=10)
    draw1.grid(row=2, column=0, sticky=tkinter.W, padx=10)

    startlabel2.grid(row=4, column=0, sticky=tkinter.W, padx=10)
    startentry2.grid(row=4, column=1, sticky=tkinter.W, padx=10)
    endlabel2.grid(row=5, column=0, sticky=tkinter.W, padx=10)
    endentry2.grid(row=5, column=1, sticky=tkinter.W, padx=10)
    label2.grid(row=7, column=0, sticky=tkinter.W, columnspan=2, padx=10)
    draw2.grid(row=6, column=0, sticky=tkinter.W, padx=10)

    startlabel3.grid(row=8, column=0, sticky=tkinter.W, padx=10)
    startentry3.grid(row=8, column=1, sticky=tkinter.W, padx=10)
    endlabel3.grid(row=9, column=0, sticky=tkinter.W, padx=10)
    endentry3.grid(row=9, column=1, sticky=tkinter.W, padx=10)
    label3.grid(row=11, column=0, sticky=tkinter.W, columnspan=3, padx=10)
    draw3.grid(row=10, column=0, sticky=tkinter.W, padx=10)

    method.grid(row=1, column=0, sticky=tkinter.W)
    eventloglabel.grid(row=2, column=0, sticky=tkinter.W)
    eventlog.grid(row=3, column=0, sticky=tkinter.W)
    shownodes_label.grid(row=4, column=0)
    shownodes_check.grid(row=4, column=1)
    showedges_label.grid(row=5, column=0)
    showedges_check.grid(row=5, column=1)
    showlabels_label.grid(row=6, column=0)
    showlabels_check.grid(row=6, column=1)

    rootwin.mainloop()

def astar(graph, start, stop, heuristic):
    """Performs the A* search algorithm on a graph.
    """

    heap = []
    came_from = {}
    gscore = {}
    fscore = {}

    gscore[start] = 0
    fscore[start] = heuristic(graph, start)


    print(f"Start: {start}, end: {stop}")
    heapq.heappush(heap, (fscore[start], start))

    while len(heap) > 0:
        _, highest = heapq.heappop(heap)
        
        if highest == stop:
            path = []

            while highest in came_from:
                path.append((came_from[highest], highest))
                highest = came_from[highest]
            print("Astar done success")

            return path

        for conn in graph.edges_from(highest):
            potential_gscore = gscore[highest] + graph.dist_between(highest, conn)

            if potential_gscore < gscore.get(conn, float('inf')):
                in_list = False
                came_from[conn] = highest
                gscore[conn] = potential_gscore
                fscore[conn] = potential_gscore + heuristic(graph, conn)

                # Determine if conn is already in the priority queue
                for entry in heap:
                    if entry[1] == conn:
                        in_list = True

                if in_list is False:
                    heapq.heappush(heap, (fscore[conn], conn))
    print("Astar done fail")

    return None

def dijkstra(graph: Graph, start: str, end: str, weight_of) -> List[Tuple[str]]:
    """Performs Dijkstra's algorithm on the graph using the safety score as a
    priority in the queue, using some node as a starting point. It returns a
    list of edges from the start node to the end node. For each edge, the algorithm
    calls a weight function, taking the graph and endpoints of an edge as
    parameters, and determines the weight of the edge.
    """

    heap: List[Tuple[float, str]] = []
    visited: Set[str] = set()
    dists: Dict[str, Tuple[float, Optional[str]]] = {}

    print(f"Start: {start}, end: {end}")

    # Fill out the initial distance table
    for node in graph.nodes:
        dists[node] = (float("inf"), None)

    # Initial node
    dists[start] = (0, None)
    heapq.heappush(heap, (0, start))

    # Find the shortest path
    while len(heap) > 0:
        _, node = heapq.heappop(heap)

        for conn in graph.edges_from(node):
            new_dist = dists[node][0] + weight_of(graph, node, conn)

            if new_dist < dists[conn][0]:
                dists[conn] = (new_dist, node)

            if conn not in visited:
                visited.add(conn)
                heapq.heappush(heap, (weight_of(graph, node, conn), conn))

    # Retrieve the shortest path
    path = []
    current: Optional[str] = end

    while current is not None:
        if dists[current][1] is not None:
            path.append((dists[current][1], current))

        current = dists[current][1]

    return path

print("Loading model..")
model = YOLO("component3/yolov8_runs/exp/weights/best.pt")
graph = Graph(open("component4/data.txt", "r"), open("component4/edge_images.txt", "r"))
setup_gui(graph, model)
