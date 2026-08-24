from pathlib import Path
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
import os
from dotenv import load_dotenv



folder = Path(r"C:\Users\Rashi Verma\Desktop\ticket_support_intelligence")

# Step 1: Load each file as a LangChain "Document" object
documents = []
for file_path in folder.glob("*.txt"):
    raw_text = file_path.read_text(encoding="utf-8")
    cleaned_text = "\n".join(raw_text.split("\n")[3:])  # same fix as your NLP preprocessing
    documents.append(Document(page_content=cleaned_text, metadata={"source": file_path.stem}))

print(f"Loaded {len(documents)} documents.")

# Step 2: Load the embedding model (downloads once, ~90MB, then cached locally)
embedding_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

# Step 3: Build the FAISS vector store -- this embeds every document AND stores them, in one step
vector_store = FAISS.from_documents(documents, embedding_model)

print("FAISS vector store built successfully.")

# Step 4: Test retrieval -- ask a question, see which document(s) come back as most relevant
query = "the app crashes every time I open it"
results = vector_store.similarity_search(query, k=2)  # k=2 means "give me the top 2 most similar documents"

for i, doc in enumerate(results):
    print(f"\n--- Result {i+1} (source: {doc.metadata['source']}) ---")
    print(doc.page_content[:200])  # first 200 characters, just to preview

# -----------------------------------------------------------------------------------------------------------------------------------------------
load_dotenv()

# Step 5: Set up the LLM
from langchain_groq import ChatGroq

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("GROQ_API_KEY"),
)

# Step 6: Manual RAG -- retrieve relevant docs, build a grounded prompt, call the LLM directly
query = "My app keeps crashing, what should I do?"

retrieved_docs = vector_store.similarity_search(query, k=2)
context_text = "\n\n".join(doc.page_content for doc in retrieved_docs)

prompt = f"""Answer the customer's question using ONLY the context below.
If the context doesn't contain a relevant answer, say so honestly.

Context:
{context_text}

Question: {query}

Answer:"""

response = llm.invoke(prompt)

print("Answer:", response.content)
print("\nSource document(s):")
for doc in retrieved_docs:
    print("-", doc.metadata["source"])