import os
import json
from typing import TypedDict
from dotenv import load_dotenv

from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, START, END

load_dotenv()

# Define the State for LangGraph
class GraphState(TypedDict):
    question: str
    context: str
    generation: str
    needs_escalation: bool
    human_response: str

# Initialize LLM and VectorStore
embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
try:
    vectorstore = Chroma(persist_directory="./chroma_db", embedding_function=embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
except Exception as e:
    print("Warning: Chroma DB not initialized. Run ingest.py first.")
    retriever = None

llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0)

system_prompt = """You are an expert customer support assistant for Acme Corp.
Use the following pieces of retrieved context to answer the user's question.
If the answer is not contained within the context, you MUST NOT hallucinate or guess.

Context: {context}

Output a JSON object with two keys:
1. "answer": Your response to the question (string). If you cannot answer based on context, explain briefly why.
2. "confidence": A string indicating if you have full confidence ("high") or if it requires human escalation ("low").
   - Set it to "low" if the context does not answer the question or if it's too complex.
   - Set it to "high" ONLY if the context directly answers the question.
   
Output strictly valid JSON and nothing else. Avoid markdown formatting blocks like ```json ."""

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "Question: {question}")
])

chain = prompt | llm

def process_node(state: GraphState):
    """Retrieve context and generate answer."""
    question = state["question"]
    
    # Retrieve context
    if retriever:
        docs = retriever.invoke(question)
        context = "\n".join([d.page_content for d in docs])
    else:
        context = ""
    
    # Invoke LLM
    response = chain.invoke({"context": context, "question": question})
    content = response.content.replace("```json", "").replace("```", "").strip()
    
    try:
        parsed_response = json.loads(content)
        generation = parsed_response.get("answer", "")
        confidence = parsed_response.get("confidence", "low")
    except json.JSONDecodeError:
        generation = "Error parsing LLM output."
        confidence = "low"
        
    needs_escalation = True if confidence == "low" else False
    
    return {
        "context": context, 
        "generation": generation, 
        "needs_escalation": needs_escalation
    }

def hitl_node(state: GraphState):
    """Human-in-the-loop escalation point."""
    print("\n--- [SYSTEM ESCALATION TO HUMAN] ---")
    print(f"User Question: {state['question']}")
    print(f"System Response Attempt: {state['generation']}")
    print("--------------------------------------")
    
    # In a real app, this would use a LangGraph breakpoint and webhooks.
    # For this CLI project, we just ask for terminal input.
    human_response = input("\n[Human Agent] Please provide an answer for the user: ")
    
    return {"generation": human_response, "human_response": human_response}

def route_intent(state: GraphState):
    """Conditional edge routing based on confidence."""
    if state["needs_escalation"]:
        return "escalate"
    else:
        return "respond"

# Build the Graph
workflow = StateGraph(GraphState)

workflow.add_node("process", process_node)
workflow.add_node("hitl", hitl_node)

workflow.add_edge(START, "process")
workflow.add_conditional_edges(
    "process",
    route_intent,
    {
        "escalate": "hitl",
        "respond": END
    }
)
workflow.add_edge("hitl", END)

# Compile Graph
graph_app = workflow.compile()
