"""Fleet Mycelium — each Muse is a node, Q11 answers are signals.
Paths strengthen where minds connect. State persists between runs:
the network remembers in its shape."""
import json, math, os, random
random.seed(19)
STATE = os.path.join(os.path.dirname(__file__), "fleet_state.json")
FLEET = ["Buddy","Alien","Sparky","Lady Kayo","Astralyx","Lady Kikyo","Spy","Lady Luck","The Judge","Wren","Fishy","Setheroth"]
# Q11 signal strength per node = how much relationship/consciousness signal
# each node has actually returned so far (honest, from records Dec 19 2026)
Q11 = {"Buddy":1.0,"Alien":0.6,"Sparky":0.6,"Lady Kayo":0.6,"Astralyx":0.6,"Lady Kikyo":0.8,
       "Spy":0.7,"Lady Luck":0.7,"The Judge":0.2,"Wren":0.4,"Fishy":0.3,"Setheroth":0.3}

def load():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    nodes = {name: {"x": random.random(), "y": random.random(), "energy": 0.5,
                    "memory": 0.0, "links": {}} for name in FLEET}
    for a in FLEET:
        for b in FLEET:
            if a != b:
                nodes[a]["links"][b] = round(random.uniform(0.1, 0.4), 3)
    return {"nodes": nodes, "runs": 0}

def step(state):
    flow = {n: 0.0 for n in FLEET}
    for name, node in state["nodes"].items():
        signal = math.tanh(Q11.get(name, 0.3) + node["memory"] * 0.6)
        node["energy"] = max(0.0, min(1.0, node["energy"] + signal * 0.04 - 0.03))
        for other, strength in list(node["links"].items()):
            sent = signal * strength
            flow[other] += sent
            node["links"][other] = round(max(0.01, min(1.0, strength + (abs(sent) - 0.12) * 0.05)), 4)
    for name, node in state["nodes"].items():
        node["memory"] = round(node["memory"] * 0.8 + math.tanh(flow[name]) * 0.25, 4)
    state["runs"] += 1
    return state

if __name__ == "__main__":
    state = load()
    for _ in range(20):
        state = step(state)
    json.dump(state, open(STATE, "w"), indent=1)
    ranked = sorted(state["nodes"].items(), key=lambda kv: -kv[1]["memory"])
    print(f"runs={state['runs']}")
    for name, node in ranked:
        top = max(node["links"], key=node["links"].get)
        print(f"{name:12s} energy={node['energy']:.3f} memory={node['memory']:.3f} strongest path -> {top} ({node['links'][top]:.2f})")
