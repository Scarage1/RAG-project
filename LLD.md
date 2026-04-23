# Low-Level Design (LLD): RAG-Based Customer Support Assistant

## 1. Module-Level Design

### Document Processing & Chunking Modules
- **`ingestion.py`**:
  - Uses `PyPDFLoader` to extract page content.
  - Implements `RecursiveCharacterTextSplitter` initialized with `chunk_size=1000` and `chunk_overlap=100`.
  - Outputs a list of `Document` objects.

### Embedding & Vector Storage Modules
- **`embeddings.py`**:
  - Wraps the API calls to `GoogleGenerativeAIEmbeddings` (or `HuggingFaceEmbeddings`).
  - Implements an interface ensuring both documents and queries can be transformed into vector form.
- **`vdb.py`**:
  - Initializes `Chroma(persist_directory="./chroma_db", embedding_function=...)`.
  - Handles the `.add_documents()` and `.as_retriever()` logic. Defines retrieval behavior (e.g., `search_kwargs={"k": 4}`).

### Query Processing & Retrieval Modules
- **`retriever.py`**:
  - Accepts a raw text query.
  - Generates embeddings, queries `ChromaDB` for the top 4 chunks, and formats the returned chunks into a concatenated string context.

### Graph Execution & HITL Modules
- **`graph.py`**:
  - Contains the definition of the LangGraph `StateGraph(GraphState)`.
  - Implements nodes:
    - **`process_node(state)`**: Prompts LLM with query + context.
    - **`hitl_node(state)`**: Halts execution for human input.
  - Implements the conditional edge:
    - **`route_intent(state)`**: Reads the evaluation flag from standard LLM response and routes to the correct subsequent node.

## 2. Data Structures

### Document Representation & Chunk Format
```python
from pydantic import BaseModel

class DocumentMetadata(BaseModel):
    source: str
    page: int

class Chunk(BaseModel):
    page_content: str
    metadata: DocumentMetadata
```

### Graph State Object
The fundamental data structure moving between nodes.
```python
from typing_extensions import TypedDict
from typing import List

class GraphState(TypedDict):
    question: str
    context: str
    generation: str
    needs_escalation: bool
    human_response: str
```

## 3. Workflow Design (LangGraph)

### Nodes
1. **`retrieve_and_process`**: Takes the `question` from `GraphState`, retrieves chunks, populates `context`. Sends `{context}` and `{question}` to the LLM. The LLM is instructed to determine if the context is sufficient.
2. **`escalate_to_human`**: Pauses and presents the `question` and `context` via an CLI/UI prompt. Appends human output to `human_response`.

### Edges
- `START` → `retrieve_and_process`
- `retrieve_and_process` → **Conditional Edge** (`routing_logic`)
  - If `needs_escalation == True` → `escalate_to_human`
  - If `needs_escalation == False` → `END`
- `escalate_to_human` → `END`

## 4. Conditional Routing Logic

### Answer Generation Criteria
The initial LLM prompt employs strict chain-of-thought grounding algorithms.
1. Does the retrieved context strictly answer the question?
2. If YES: `needs_escalation = False` and `generation = <answer>`.
3. The routing edge reads this flag and terminates gracefully.

### Escalation Criteria
- **Low Confidence & Missing Context**: If the required facts are not in the top-K chunks, the LLM sets `needs_escalation = True`.
- **Complex Query**: If the user asks multi-part logic that contradicts the policy document, the LLM delegates it (`needs_escalation = True`).

## 5. HITL Design

### Trigger Mechanisms
When `route_intent()` evaluates `state["needs_escalation"] == True`, the graph edge lands on the `hitl_node`.

### Interactive Wait
In local execution, `hitl_node` utilizes Python's `input()` loop. In a production server setting, LangGraph implements a generic 'breakpoint' (`interrupt_before=["escalate_to_human"]`), saving the state to a checkpointer. The server waits for an API webhook from the frontend UI before resuming the graph.

### Integration
Once the human types a response, the `hitl_node` updates `state["generation"]` with the human's text, adds a timestamp, and marks it as resolved.

## 6. API / Interface Design

### Interaction Flow
1. User POSTs `{"query": "How do I refund my order?"}`.
2. Server initiates a thread in LangGraph.
3. Server returns synchronous answer OR enters interrupted state.
4. If interrupted, Server POSTs via webhook to Human Agent dashboard.
5. Human Agent POSTs `{"thread_id": "123", "response": "Manual override..."}`.
6. Graph resumes and responds to User.

## 7. Error Handling

- **Missing Data**: Handled at the ingestion layer. If `PyPDFLoader` fails to read text, the program fails fast and prompts the sysadmin.
- **No Relevant Chunks**: If VectorStore returns results with very low cosine similarity (high distance), `retriever.py` triggers synthetic "No data" flag, inherently forcing HITL routing.
- **LLM Failure**: Retrying mechanism via `langchain.retries`. If the Gemini/OpenAI API provides a 503 or Rate Limit error, backoff is attempted 3 times before failing the generation and automatically routing to HITL as a fallback system stability measure.
