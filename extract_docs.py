import os
import docx
import re

def extract_documents(docx_path):
    # 1. Create the output folder if it doesn't exist
    output_dir = 'project_docs'
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created folder: {output_dir}")

    # 2. Read the full document
    print(f"Reading {docx_path}...")
    try:
        doc = docx.Document(docx_path)
    except Exception as e:
        print(f"Error opening document: {e}")
        return

    full_text = '\n'.join([para.text for para in doc.paragraphs])

    # 3. Split the document every time we see [DOC-XXX]
    # This regex looks for [DOC- followed by numbers, capturing the whole document section
    docs = re.split(r'(?=\[DOC-\d{3}\])', full_text)

    # 4. Save them as individual text files
    saved_count = 0
    for i, doc_content in enumerate(docs):
        doc_content = doc_content.strip()
        if not doc_content.startswith('[DOC-'):
            continue # Skip the title page / intro text
            
        # Determine the file name based on the content
        if "Meeting" in doc_content:
            category = "meeting"
        elif "Risk Register" in doc_content:
            category = "risk_log"
        elif "Supplier Email" in doc_content:
            category = "email"
        else:
            category = "misc"
            
        # Extract the DOC number for the filename (e.g., DOC-001)
        doc_num_match = re.search(r'\[DOC-(\d{3})\]', doc_content)
        doc_num = doc_num_match.group(1) if doc_num_match else str(i)
        
        file_name = f"{category}_{doc_num}.txt"
        file_path = os.path.join(output_dir, file_name)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(doc_content)
            
        saved_count += 1
        print(f"✅ Saved: {file_path}")

    print(f"\nSuccessfully extracted {saved_count} documents into the '{output_dir}' folder!")

if __name__ == "__main__":
    extract_documents('GF_Project_Documents.docx')