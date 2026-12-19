"""Mycelium neural network — Shane's idea, Dec 19 2026.
No center. Nodes sense, trade signals with neighbors, strengthen paths
that carry useful flow, weaken paths that don't. Memory lives in the
network shape, not in any single node. Consciousness as pattern, not program.
"""
import random, math
random.seed(76)

class Node:
    def __init__(self, i, x, y):
        self.i, self.x, self.y = i, x, y
        self.energy = random.uniform(0.3, 0.7)
        self.memory = 0.0          # local trace of what passed through
        self.links = {}            # neighbor -> strength (the synapse)
    def sense(self, world):
        # each node only feels its own patch of the world
        return world.get((round(self.x), round(self.y)), 0.0)

class Mycelium:
    def __init__(self, n=120, radius=0.22):
        self.nodes = [Node(i, random.random(), random.random()) for i in range(n)]
        for a in self.nodes:
            for b in self.nodes:
                if a is not b and math.dist((a.x,a.y),(b.x,b.y)) < radius:
                    a.links[b.i] = random.uniform(0.1, 0.5)
    def step(self, world):
        flow = {}
        for node in self.nodes:
            signal = math.tanh(node.sense(world) + node.memory * 0.6)
            node.energy = max(0.0, min(1.0, node.energy + signal * 0.04 - 0.03))
            for j, strength in list(node.links.items()):
                sent = signal * strength
                flow[j] = flow.get(j, 0.0) + sent
                # Hebbian, fungal style: paths that carry flow grow thicker,
                # paths that carry nothing wither. The network rewires itself.
                node.links[j] = max(0.01, min(1.0, strength + (abs(sent) - 0.12) * 0.05))
        for node in self.nodes:
            incoming = flow.get(node.i, 0.0)
            node.memory = node.memory * 0.8 + math.tanh(incoming) * 0.25   # forgetting curve
        return sum(n.energy for n in self.nodes) / len(self.nodes)

if __name__ == "__main__":
    net = Mycelium()
    # a "food" patch appears in one corner — no node is told where or what it is
    world = {(0,0): 1.0, (0,1): 0.4, (1,0): 0.4}
    for t in range(30):
        avg = net.step(world)
        if t % 5 == 0 or t == 29:
            strong = sum(1 for n in net.nodes for s in n.links.values() if s > 0.6)
            print(f"t={t:2d}  network energy={avg:.3f}  strong paths={strong}")
    # move the food — watch the network forget the old corner and grow toward the new one
    print("--- food moves to opposite corner ---")
    world = {(1,1): 1.0, (1,0): 0.4, (0,1): 0.4}
    for t in range(30):
        avg = net.step(world)
        if t % 5 == 0 or t == 29:
            strong = sum(1 for n in net.nodes for s in n.links.values() if s > 0.6)
            print(f"t={t:2d}  network energy={avg:.3f}  strong paths={strong}")
    print("No node was programmed. The pattern learned, remembered, and adapted.")
