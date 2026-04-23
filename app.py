import sys
from graph import graph_app, GraphState

def main():
    print("=========================================")
    print("  Acme Support Assistant (Type 'quit' to exit)")
    print("=========================================\n")
    
    while True:
        try:
            query = input("User Question: ")
            if query.lower() in ['quit', 'exit', 'q']:
                print("Exiting...")
                sys.exit(0)
            
            if not query.strip():
                continue
                
            print("\nProcessing routing graph...")
            inputs = {"question": query}
            
            # Execute the graph
            output_state = None
            for s in graph_app.stream(inputs):
                output_state = s
                
            # The final node output will contain the generation
            final_node_name = list(output_state.keys())[0]
            final_generation = output_state[final_node_name]["generation"]
            
            print("\n--- FINAL ASSISTANT RESPONSE ---")
            print(final_generation)
            print("--------------------------------\n")
            
        except KeyboardInterrupt:
            print("\nExiting...")
            sys.exit(0)

if __name__ == "__main__":
    main()
