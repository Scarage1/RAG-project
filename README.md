# RAG-Based Customer Support Assistant

This repository contains the implementation and design documents for the RAG (Retrieval-Augmented Generation) Internship Project. 

## Overview
This system is an automated Customer Support assistant powered by Google Gemini, LangChain, and LangGraph. It strictly references an embedded PDF knowledge base using ChromaDB and features a deterministic graph-based routing edge that automatically escalates low-confidence interactions to a Human-in-The-Loop (HITL) breakpoint.

## Project Deliverables
All required mandatory documents are saved as standard PDFs in the root directory:
- **`HLD.pdf`** : High-Level System Architecture and routing design.
- **`LLD.pdf`** : Low-Level Code Architecture and LangGraph state logic.
- **`Technical_Documentation.pdf`** : An explanation of strategies, trade-offs, chunk sizes, and vector retrieval semantics.

*(Note: Original `.md` files are also retained for ease of editing).*

## Getting Started (Local Setup)
If you wish to test the functioning project natively:

1. Clone the repository and initialize a virtual environment:
   ```bash
   git clone git@github.com:Scarage1/RAG-project.git
   cd RAG-project
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install the required dependencies:
   ```bash
   pip install langchain langchain-community langgraph chromadb pypdf langchain-google-genai reportlab
   ```

3. Configure your API Keys:
   Create a `.env` file in the root directory:
   ```bash
   GEMINI_API_KEY="your_api_key_here"
   ```

4. Generate the DB and index it into ChromaDB:
   ```bash
   python create_pdf.py  # Generates the fake Acme Corp policy PDF
   python ingest.py      # Chunks and embeds it
   ```

5. Run the Customer Application:
   ```bash
   python app.py
   ```

## Features
- **Retrieval-Augmented Verification**: Never hallucinates pricing or policy. Grounds everything in the source dataset.
- **Stateful Node Generation**: Uses `LangGraph` for complex conversational flow evaluations.
- **Automatic Fallbacks**: Employs an LLM intent routing layer to hand off unsupported questions back to human operators seamlessly.
