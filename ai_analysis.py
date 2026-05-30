import heapq
from collections import deque

class Node:
    def __init__(self, state, parent, action, g, h):
        self.state = state      # Current Suspicion Score
        self.parent = parent
        self.action = action
        self.g = g              # Cost from start (number of actions taken)
        self.h = h              # Heuristic estimate to goal
        self.f = g + h
        
    def __lt__(self, other):
        return self.f < other.f

class AIVulnerabilityAnalyzer:
    def __init__(self, target_score=50):
        self.target_score = target_score
        self.start_state = 0
        # The Actions in our State-Space and their impact (Cost is always 1 step)
        self.actions = {
            "Tab Switch": 15,
            "Exit Fullscreen": 10,
            "Copy/Paste Attempt": 20,
            "Suspicious Key Sequence": 5
        }
        self.max_impact = max(self.actions.values())

    def _heuristic(self, state):
        """
        Admissible Heuristic: Assumes the student can perfectly execute the highest 
        impact action every time. It never overestimates the number of steps to the goal,
        proving admissibility and consistency.
        """
        if state >= self.target_score:
            return 0
        return (self.target_score - state) / self.max_impact

    def run_a_star(self):
        open_list = []
        closed_set = set()
        
        start_node = Node(self.start_state, None, None, 0, self._heuristic(self.start_state))
        heapq.heappush(open_list, start_node)
        
        while open_list:
            current_node = heapq.heappop(open_list)
            
            if current_node.state >= self.target_score:
                # Goal reached - reconstruct path
                path = []
                curr = current_node
                while curr.parent is not None:
                    path.append({"action": curr.action, "resulting_score": curr.state})
                    curr = curr.parent
                path.reverse()
                return {
                    "algorithm": "A* Search",
                    "path": path,
                    "steps": len(path),
                    "nodes_expanded": len(closed_set),
                    "admissible_heuristic_used": True
                }
                
            closed_set.add(current_node.state)
            
            for action_name, impact in self.actions.items():
                new_state = current_node.state + impact
                if new_state not in closed_set:
                    g = current_node.g + 1 # Each action costs 1 step
                    h = self._heuristic(new_state)
                    neighbor = Node(new_state, current_node, action_name, g, h)
                    heapq.heappush(open_list, neighbor)
        return None

    def run_bfs(self):
        queue = deque([(self.start_state, [])])
        closed_set = set()
        nodes_expanded = 0
        
        while queue:
            current_state, path = queue.popleft()
            
            if current_state >= self.target_score:
                return {
                    "algorithm": "Breadth-First Search (BFS)",
                    "path": path,
                    "steps": len(path),
                    "nodes_expanded": nodes_expanded,
                    "admissible_heuristic_used": False
                }
                
            if current_state in closed_set:
                continue
                
            closed_set.add(current_state)
            nodes_expanded += 1
            
            for action_name, impact in self.actions.items():
                new_state = current_state + impact
                queue.append((new_state, path + [{"action": action_name, "resulting_score": new_state}]))
        return None

def compare_algorithms():
    analyzer = AIVulnerabilityAnalyzer(target_score=50)
    a_star_result = analyzer.run_a_star()
    bfs_result = analyzer.run_bfs()
    return {
        "A_Star": a_star_result,
        "BFS": bfs_result,
        "empirical_conclusion": f"A* expanded {a_star_result['nodes_expanded']} nodes while BFS expanded {bfs_result['nodes_expanded']} nodes. A* is empirically more efficient in space/time trade-offs due to the admissible heuristic."
    }
