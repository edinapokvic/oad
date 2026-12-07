# Conceptual Design and Class Diagrams

The diagrams show implemented types and conceptual components around the functional modules. The module stereotype denotes a Python module.

## Chat, workflow, and data models

```mermaid
classDiagram
direction LR
class ChatManager {
  -threadId
  +sendMessage(text)
  +appendRecommendations(response)
}
class RecommendationsRouter {
  <<module>>
  +chat(thread_id, request)
}
class AgentGraph {
  <<module>>
  +create_agent(checkpointer)
}
class MemorySaver {
  <<LangGraph>>
}
class AgentState {
  <<TypedDict>>
  +messages
  +user_preferences
  +retrieved_items
  +draft_recommendations
  +input_allowed
  +next_step
}
class UserRequest {
  +message
}
class Response {
  +mode
  +content
}
class ClarifyingQuestion {
  +question
  +options
}
class RecommendationResponse {
  +summary
  +recommendations
}
class RecommendationItem {
  +item_id
  +title
  +description
  +explanation
}
ChatManager ..> RecommendationsRouter : POST with threadId
RecommendationsRouter ..> UserRequest
RecommendationsRouter ..> Response
RecommendationsRouter ..> AgentGraph : invoke
AgentGraph ..> AgentState
AgentGraph ..> MemorySaver : checkpoints per thread
Response --> ClarifyingQuestion : clarify
Response --> RecommendationResponse : recommend
RecommendationResponse "1" *-- "0..*" RecommendationItem
```

The graph stores preferences in a dictionary in AgentState. It does not instantiate the example UserPreferences schema.

## Catalog and recommendation

```mermaid
classDiagram
direction LR
class AgentNodes {
  <<module>>
  +input_guardrail_node(state)
  +preference_elicitation_node(state)
  +retrieval_node(state)
  +recommendation_node(state)
  +finalize_response_node(state)
}
class Indexing {
  <<module>>
  +index_dataset(raw_file_path)
  +get_vectordb()
}
class Chroma {
  <<LangChain>>
  +add_documents(documents)
  +similarity_search(query, k)
}
class HuggingFaceEmbeddings {
  <<LangChain>>
}
class ChatOpenAI {
  <<LangChain>>
  +with_structured_output(schema)
}
class InputGuardrails {
  <<module>>
  +validate_input(query)
}
class OutputGuardrails {
  <<module>>
  +validate_output(text, documents)
}
AgentNodes ..> InputGuardrails
AgentNodes ..> Indexing : opens the catalog
AgentNodes ..> ChatOpenAI : model mode
AgentNodes ..> OutputGuardrails
Indexing ..> Chroma
Chroma ..> HuggingFaceEmbeddings : index and query
```
