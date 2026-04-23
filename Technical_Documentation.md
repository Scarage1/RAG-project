# Technical Documentation: RAG-Based Customer Support Assistant

## 1. Introduction

### What is RAG?
Retrieval-Augmented Generation (RAG) is an architectural framework that improves the efficacy of Large Language Model (LLM) applications by dynamically retrieving facts from an external knowledge base to ground the model's textual generation. Rather than retraining or fine-tuning models on proprietary data—which is costly and prone to staleness—RAG ensures generated responses are factually accurate, verifiable, and up-to-date.

### Why it is needed
In enterprise environments, particularly customer support, LLMs inherently pose a risk of hallucinating policies or prices, leading to negative customer experiences or brand liability. RAG solves this by strictly forcing the model to read specific, pre-verified documents before answering.

### Use Case Overview
This project builds an automated Customer Support Bot. It ingests an organizational policy PDF, allowing users to ask natural language questions about returns, shipping, and policies. If the bot is ever unsure, it safely transfers control to a live human operator.

## 2. System Architecture

The architecture represents a directed acyclic processing pipeline combined with a stateful cyclic routing workflow:
1. **Ingestion Layer:** Raw PDFs are normalized, chunked securely, vectorized, and persisted in a ChromaDB volume.
2. **Retrieval Layer:** Cosine similarity algorithms match the vectorized user query against the vector store.
3. **Execution Layer:** A sophisticated LangGraph structure compiles the retrieved context and user query into a prompt, triggering an LLM. An inline evaluation mechanism within the prompt establishes if the response is confidently answerable.
4. **Resolution Layer:** Based on the execution result, the system automatically fulfills the query or halts execution to prompt an authorized Human Agent.

## 3. Design Decisions

### Chunk Size Choice
**Decision:** `chunk_size = 1000`, `chunk_overlap = 100`  
**Logic:** A 1000-character split provides enough standalone textual context for the LLM to understand paragraph-level semantics without diluting the semantic weight of the embeddings. A 100-character overlap prevents critical sentences from being split in half across chunks.

### Embedding Strategy
**Decision:** Dense vector embeddings (e.g., Google Generative AI / OpenAI embeddings arrayed in N-dimensional space).  
**Logic:** Best performance for generalized semantic intent matching. Traditional term-frequency (BM25) matching fails when customers use synonyms (e.g., 'refund' vs 'money back').

### Retrieval Approach
**Decision:** Top-k (`k=4`) Cosine Similarity retrieval.  
**Logic:** Extracting the 4 most similar chunks yields ~4000 characters of context. This easily fits into the model's context window while minimizing token processing costs and response latency. 

### Prompt Design Logic
The system's core prompt is engineered for strict adherence to context and binary structural output.
It directs the model to output a parsable JSON/dictionary:
`{"answer": "...", "confidence": "high|low"}`
This guarantees the workflow engine can programmatically evaluate the intent of the model.

## 4. Workflow Explanation (LangGraph Usage)

LangGraph tracks the conversation in a persistent `StateGraph`. 
Unlike legacy LangChain chains which flow linearly (`A -> B -> C`), LangGraph incorporates edges that evaluate conditions. 

### Node Responsibilities
- **`ProcessNode`**: Runs the mathematical similarity search and executes the core LLM task.
- **`HumanNode`**: Suspends graph resolution, triggering synchronous user-cli input. 

### State Transitions
The workflow guarantees state immutability. Each node receives the current `GraphState`, performs mutations, and returns a dict mapping with the updated variables, which LangGraph merges into the global state.

## 5. Conditional Logic

### Intent Detection
The application leans heavily on LLM-as-a-judge for routing. Since classical NLP intent detection rules (Regex or basic classification models) struggle with the long-tail of user queries, the generation LLM performs a dual-role: it attempts to answer the prompt *and* scores its own ability to do so based on the provided text chunks.

### Routing Decisions
Once `ProcessNode` modifies the `confidence` state variable, LangGraph evaluates a predefined conditional edge. If the state indicates `low`, it structurally rewires the execution pipeline straight to `HumanNode`, completely bypassing final user dispatch.

## 6. HITL (Human-in-the-Loop) Implementation

### Role of Human Intervention
The human acts as a safety valve. When semantic ambiguity or novel scenarios (unseen in the PDF) arise, the graph executes a breakpoint. 

### Benefits and Limitations
**Benefits:** Reaches 100% accuracy and builds customer trust by never denying service maliciously or incorrectly.  
**Limitations:** Human escalation breaks the synchronous speed of automation. It requires asynchronous tracking or UI callbacks in production.

## 7. Challenges & Trade-offs

- **Retrieval Accuracy vs. Speed:** Increasing the top-K chunks to 10 might improve accuracy but increases LLM prompt evaluation time and costs.
- **Chunk Size vs. Context Quality:** Smaller chunks (200 chars) yield hyper-specific searches but lose surrounding contextual nuance.
- **Cost vs. Performance:** Evaluating "confidence" effectively requires reasonably capable models. A smaller, cheaper model might inaccurately report high confidence on a hallucination.

## 8. Testing Strategy

### Testing Approach
1. **Unit Testing:** Evaluate the document loader to ensure chunk arrays are precisely the correct length.
2. **Semantic Verification:** Query ChromaDB manually for "returns policy" and verify the correct chunk index is naturally returned.
3. **Graph Evaluation:** Force a query like "What color is the sky?" to verify the system appropriately evaluates low context and forces the HITL node.

### Sample Queries
- *Successful retrieval:* "What is your refund policy?"
- *HITL trigger:* "My shipment arrived broken but the driver was rude, what compensation can I get?" (Policy documents likely do not cover individual edge complaints, triggering human review).

## 9. Future Enhancements

- **Multi-Document Support:** Adding source tracking metadata allowing the router to filter by document collections.
- **Feedback Loop:** Saving HITL answers back into the Vector DB to gradually automate previously unseen queries.
- **Conversational Memory:** Integrating `langgraph.checkpoint.memory` to keep tracks of threads across multiple back-and-forths with the same user.
- **Deployment:** Containerizing the graph engine in Docker and exposing via a FastAPI async server.
