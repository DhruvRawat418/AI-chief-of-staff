import pandas as pd
import networkx as nx

def load_project_graph(csv_path):
    # 1. Read the synthetic data
    df = pd.read_csv(csv_path)
    G = nx.DiGraph()
    
    # 2. Build the nodes (tasks)
    for index, row in df.iterrows():
        task_id = str(row['task_id']).strip()
        G.add_node(task_id, 
                   name=row['task_name'], 
                   team=row['assigned_team'])
        
        # 3. Build the edges (dependencies)
        depends_on = str(row['depends_on'])
        if depends_on != 'nan' and depends_on.strip() != '':
            dependencies = depends_on.split(',')
            for dep in dependencies:
                dep = dep.strip()
                if dep:
                    G.add_edge(dep, task_id)
    return G

def simulate_delay(G, delayed_task, days):
    impacted = []
    
    # Safety check
    if not G.has_node(delayed_task):
        return impacted

    # 1. Get all tasks that come AFTER the delayed task
    downstream = list(nx.descendants(G, delayed_task))
    
    for task in downstream:
        # 2. Calculate "Distance" (how many hops away)
        path_length = nx.shortest_path_length(G, delayed_task, task)
        
        # 3. Smart Risk Score: Decays over distance
        raw_score = (days / 10.0) / path_length
        risk_score = round(min(raw_score, 1.0), 2)
        
        impacted.append({
            "task_id": task,
            "task_name": G.nodes[task]['name'],
            "new_risk_score": risk_score,
            "team_affected": G.nodes[task]['team'],
            "hops_away": path_length # Proves depth tracking!
        })
    return impacted