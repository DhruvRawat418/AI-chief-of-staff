import os
import chromadb
from chromadb.utils import embedding_functions
import sys

def build_knowledge_base():
    print("Initializing Local Vector Database...")
    chroma_client = chromadb.PersistentClient(path="./chroma_db")
    
    # We use Chroma's default local embedding function (no API keys needed!)
    default_ef = embedding_functions.DefaultEmbeddingFunction()
    
    collection = chroma_client.get_or_create_collection(
        name="project_memory", 
        embedding_function=default_ef
    )
    
    if collection.count() > 0:
        print(f"Database already contains {collection.count()} chunks. Ready to search!")
        return collection

    docs_dir = 'project_docs'
    if not os.path.exists(docs_dir):
        print(f"Error: {docs_dir} folder not found.")
        return None

    print(f"Reading documents from {docs_dir}...")
    
    for filename in os.listdir(docs_dir):
        if filename.endswith(".txt"):
            filepath = os.path.join(docs_dir, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                
            if not content:
                continue
                
            print(f"Embedding {filename} locally...")
            collection.add(
                documents=[content],
                metadatas=[{"filename": filename}],
                ids=[filename] 
            )
            
    print("✅ Local knowledge base built successfully!")
    return collection

def ask_project_history(collection, query_text):
    print(f"\n🔍 Searching history for: '{query_text}'")
    
    results = collection.query(
        query_texts=[query_text],
        n_results=3 
    )
    
    return results['documents'][0]

if __name__ == "__main__":
    db = build_knowledge_base()
    
    if db:
        if len(sys.argv) > 1:
            test_question = sys.argv[1]
        else:
            test_question = "What is the status of the steel supplier?"
            
        answers = ask_project_history(db, test_question)
        
        # We output a combined string of the top 3 documents for the LLM to read
        combined_context = "\n\n--- DOCUMENT ---\n\n".join(answers)
        print(combined_context)