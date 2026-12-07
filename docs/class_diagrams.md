# Konzeptioneller Entwurf und Klassendiagramme

Die Diagramme zeigen die vorhandenen Typen sowie die konzeptionellen Komponenten um die Funktionsmodule. «module» bezeichnet ein Python-Modul.

## Chat, Ablauf und Datenmodelle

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
ChatManager ..> RecommendationsRouter : POST mit threadId
RecommendationsRouter ..> UserRequest
RecommendationsRouter ..> Response
RecommendationsRouter ..> AgentGraph : invoke
AgentGraph ..> AgentState
AgentGraph ..> MemorySaver : Checkpoints pro Thread
Response --> ClarifyingQuestion : clarify
Response --> RecommendationResponse : recommend
RecommendationResponse "1" *-- "0..*" RecommendationItem
```

Der Graph verwendet ein Dictionary für Präferenzen im `AgentState`. Das im Schema-Modul vorhandene Beispielmodell `UserPreferences` wird dabei nicht instanziiert.

## Katalog und Empfehlung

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
AgentNodes ..> Indexing : öffnet den Katalog
AgentNodes ..> ChatOpenAI : Modellmodus
AgentNodes ..> OutputGuardrails
Indexing ..> Chroma
Chroma ..> HuggingFaceEmbeddings : Index und Suchanfrage
```
