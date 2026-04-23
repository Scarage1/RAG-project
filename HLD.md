# High-Level Design (HLD): RAG-Based Customer Support Assistant

## 1. System Overview

### Problem Definition
Organizations struggle to handle high volumes of repetitive customer support queries efficiently. Human agents spend considerable time searching through manuals, FAQs, and policies to provide accurate responses. When chatbots are employed, they often suffer from "hallucinations" or provide generic answers without referring to the company's actual knowledge base.

### Scope of the System
This system implements a Retrieval-Augmented Generation (RAG) based customer support assistant designed to accurately answer incoming questions based strictly on a curated PDF knowledge base. The system evaluates the intent and context of each query using a graph-based workflow engine (`LangGraph`), ensuring precision. A critical feature of this system is the integration of a Human-in-the-Loop (HITL) module, which intelligently escalates queries to a human agent when the system has low confidence, lacks context, or detects complex inquiries.

## 2. Architecture Diagram

```mermaid
graph TD
    %% User Interfaces
    UI[User Interface / CLI] --> Router[Routing Node]
    
    %% Ingestion Pipeline
    subgraph Data Ingestion Pipeline
        PDF[PDF Documents] --> Loader[Document Loader]
        Loader --> Chunker[Text Splitter / Chunker]
        Chunker --> Embeddings[Embedding Model]
        Embeddings --> VDB[(ChromaDB Vector Store)]
    end

    %% Processing & LangGraph
    subgraph Execution & LangGraph Workflow
        Router --> |Process Intent| RNode[Retrieval Node]
        RNode --> VDB
        VDB -.-> RNode
        RNode --> LLMNode[LLM Processing Node]
        
        LLMNode --> Eval{Evaluate Confidence}
        Eval --> |High Confidence| Output[Response Generation]
        Eval --> |Low Confidence / Missing Context| HITL[Human-In-The-Loop Node]
    end

    %% Outputs
    Output --> UI
    HITL --> HumanAgent[Human Support Staff]
    HumanAgent --> |Provide Answer| Output
```

## 3. Component Description

### Document Loader
Responsible for consuming raw PDF files and extracting structured text from them. It strips out unnecessary formatting and retrieves raw string content.

### Chunking Strategy
Due to token limits on LLMs, the document is broken down into smaller, manageable pieces (chunks) with a slight overlap. This ensures that context isn't lost between boundaries of consecutive chunks.

### Embedding Model
Converts textual chunks into dense numerical vectors (embeddings), mapping the semantic meaning of the text into high-dimensional space.

### Vector Store (ChromaDB)
The database that persistently stores and indexes the embeddings. It uses cosine similarity (or a similar distance metric) to perform rapid semantic searches over the document chunks.

### Retriever
The component that bridges the incoming query with the Vector Store. It takes the user's query, converts it to an embedding, and queries ChromaDB for the top-k most similar chunks.

### LLM (Large Language Model)
The generation engine that synthesizes the retrieved chunks and the user's query into a coherent, accurate response. It is instructed to strictly answer from the retrieved context.

### Graph Workflow Engine (LangGraph)
Controls the state and logic flow of the system. It handles branching logic, defining states (like the user input state, the retrieved context, and the generation output), and connecting components via defined edges.

### Routing Layer
Analyzes user intent at the point of processing. Based on the perceived intent (e.g., standard inquiry vs. complaint), it can route the flow to specific nodes.

### HITL Module
An escalation point. When the system detects that it does not have the necessary retrieved information, or the model's confidence is low, the workflow redirects the state to a human agent for manual intervention.

## 4. Data Flow

### PDF Ingestion Lifecycle:
1. **Load**: PDF document is parsed into string format.
2. **Chunk**: Text is split into 1000-character chunks with a 100-character overlap.
3. **Embed**: Chunks are processed by the embedding model into vectors.
4. **Store**: Vectors + metadata are inserted into ChromaDB.

### Query Lifecycle:
1. **Input**: User submits a query via CLI/Web.
2. **Intent Analysis**: LangGraph routes the query.
3. **Retrieve**: The system queries ChromaDB for contextual chunks matching the input.
4. **Generate**: The LLM analyzes the context. If context answers the query, it generates the response.
5. **Evaluate (HITL)**: If the LLM indicates a lack of knowledge, LangGraph routes the state to the HITL node. A human provides the response, resolving the node.
6. **Output**: The user receives the final answer.

## 5. Technology Choices

- **Vector Database**: `ChromaDB`. Chosen because it is lightweight, runs locally, is highly optimized for Python environments, and integrates natively with LangChain.
- **Workflow Engine**: `LangGraph`. Selected for its ability to manage cyclic graphs and state persistence, making it the perfect tool to build deterministic routing and HITL features.
- **LLM / Embeddings**: `Google Gemini` (or `OpenAI GPT`). Selected for fast inference speeds, high instruction-following capabilities, and state-of-the-art embedding representations.
- **Orchestration**: `LangChain`. Used for its robust document loaders (`PyPDFLoader`) and text splitters (`RecursiveCharacterTextSplitter`).

## 6. Scalability Considerations

- **Handling Large Documents**: Shifting from local embeddings to batch API loads or localized GPU-based embedding (e.g., `HuggingFaceBgeEmbeddings`) can dramatically reduce ingestion bottlenecks.
- **Increasing Query Load**: The stateless nature of the underlying LLM calls allows the actual generative endpoints to be horizontally scaled. ChromaDB can be migrated from a local instance to a client/server deployment on AWS/GCP to handle high concurrent read volume.
- **Latency Concerns**: Setting up caching layers for semantic queries (e.g., `GPTCache`) can reduce latency for frequently asked questions to zero, entirely bypassing the retrieval and generation phases.
