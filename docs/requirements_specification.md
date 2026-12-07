# Anforderungsspezifikation

## Ziel und Geltungsbereich

Ein Gast findet Filme über einen Browser-Chat. Der Recommender fragt bei fehlendem Genre nach, merkt sich Einschränkungen für die aktuelle Sitzung und begründet seine Empfehlungen anhand des MovieLens-Katalogs. Ein Gruppenmitglied stellt die CSV bereit, baut den Index und startet die Anwendung. Benutzerkonten und sitzungsübergreifende Profile gehören nicht zum Projektumfang.

| ID | Anforderung | Akzeptanzkriterium |
|---|---|---|
| F1 | MovieLens-Katalog vorbereiten | Eine CSV mit `movieId`, `title` und `genres` lässt sich in ein leeres Indexverzeichnis importieren. Jeder Film bildet ein eigenes Dokument mit stabiler MovieLens-ID. |
| F2 | Empfehlungen im Katalog verankern | Der Agent sucht im Chroma-Vektorindex, filtert nach den Präferenzen und veröffentlicht Empfehlungen nur für eindeutige IDs aus den gefilterten Treffern. Bei fehlenden Treffern fragt er nach einer Anpassung. |
| F3 | Präferenzen aktiv erfragen | Bei einer Anfrage wie „Recommend a movie“ ohne vorhandenes Genre stellt der Agent eine Genrefrage mit auswählbaren Optionen. Eine Antwort wie „Comedy“ führt zur Suche. |
| F4 | Feedback während der Sitzung berücksichtigen | Nach „Comedy without horror“ und einem Genrewechsel bleiben Horrorfilme ausgeschlossen. Nach einer eindeutigen Ablehnung eines zuvor empfohlenen Titels bleibt dessen ID auch bei späteren Anfragen ausgeschlossen. Eine neue Sitzung beginnt mit eigenen Präferenzen. |
| F5 | Empfehlungen verständlich darstellen | Jede Empfehlung enthält Titel, Kataloggenres und eine Begründung mit Bezug zu Präferenz und Katalogdaten. Ohne Mengenangabe werden bis zu zehn passende Filme ausgegeben. |
| F6 | Eingaben und Ausgaben prüfen | Leere Eingaben und erkannte themenfremde Eingaben oder Manipulationsversuche werden vor der Suche abgefangen. Ein Entwurf mit unbekannten oder doppelten Film-IDs wird verworfen. Empfehlungstexte werden als Text dargestellt. |
| F7 | Chatinteraktion ermöglichen | Nutzer können Nachrichten eingeben, Optionen auswählen und Rückfragen sowie Filmkarten sehen. Mehrere Nachrichten desselben Chats verwenden dieselbe Sitzungs-ID. |
| T1 | Vorgegebenen Agenten-Stack verwenden | LangGraph modelliert den Ablauf und speichert Zustand mit `MemorySaver` pro `thread_id`. LangChain bindet Vektorsuche und strukturierten Modellaufruf ein. |
| T2 | Entwicklung ohne LLM-Anfragen ermöglichen | Der Mock-Modus erzeugt Empfehlungen aus Katalogtreffern ohne Chatmodell-Aufruf. Im Modellmodus verwendet die Anwendung den konfigurierten OpenAI-kompatiblen Endpoint. |

Unterstützt werden vor allem englische Genre- und Ausschlussformulierungen. Stimmungen, komplexe Freitextpräferenzen und explizite Titelwünsche sind nicht als allgemeine strukturierte Präferenzen modelliert. Die Datensatzversion und der vollständige Kataloglauf sind vor der Abgabe zu dokumentieren.
