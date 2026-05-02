import json
from flask import Flask, request, jsonify
from openai import OpenAI

# Import your custom AI engines!
from graph_engine import load_project_graph, simulate_delay
from rag_pipeline import build_knowledge_base, ask_project_history

app = Flask(__name__)

def run_ai_chief_of_staff(task_id, delay_days):
    print(f"\n🚀 Processing Webhook for Task: {task_id} ({delay_days}-day delay)...\n")

    # --- STEP 1: THE MATH ---
    project_graph = load_project_graph('facility_tasks.csv')
    impact_data = simulate_delay(project_graph, task_id, delay_days)
    impact_str = json.dumps(impact_data, indent=2)

    # --- STEP 2: THE MEMORY ---
    db = build_knowledge_base()
    query = f"What is the status of task {task_id} and its associated teams or suppliers?"
    history_docs = ask_project_history(db, query)
    history_str = "\n\n".join(history_docs)

    # --- STEP 3: THE BRAIN ---
    client = OpenAI(api_key="sk-proj-YOUR-ACTUAL-API-KEY-HERE")

    prompt = f"""
    We received a report that Task {task_id} is delayed by {delay_days} days.
    Math Impact: {impact_str}
    Historical Context: {history_str}
    Draft a 3-bullet risk warning for the project manager based on this data.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an Engineering Chief of Staff."},
            {"role": "user", "content": prompt}
        ]
    )
    
    warning_text = response.choices[0].message.content
    print("🚨 EXECUTIVE WARNING GENERATED 🚨\n")
    print(warning_text)
    return warning_text

# --- THE WEBHOOK LISTENER ---
@app.route('/webhook/delay_report', methods=['POST'])
def webhook():
    data = request.json
    t_id = data.get('task_id', 'T10')
    days = data.get('delay_days', 5)
    
    # Run the AI Pipeline
    final_warning = run_ai_chief_of_staff(t_id, days)
    
    # Return the result back to the sender
    return jsonify({"status": "success", "warning": final_warning})

if __name__ == "__main__":
    print("📡 AI Chief of Staff Server is running on port 5001...")
    app.run(port=5001)