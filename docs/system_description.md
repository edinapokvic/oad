# Systembeschreibung und Designmuster

## Architektur und Ablauf

Der MovieLens-Recommender besteht aus einem Browser-Chat, einem FastAPI-Endpunkt, einem LangGraph-Workflow und einem persistenten Chroma-Katalog. Der Browser erzeugt eine ID pro geöffneter Chat-Instanz. FastAPI startet den Graph beim Anwendungsstart einmal und übergibt die ID bei jedem Zug als `thread_id` an LangGraph.

Der Graph prüft die Nutzereingabe und aktualisiert Genrepräferenzen sowie gespeicherte Filmausschlüsse. Wenn ein Genre fehlt, gibt er eine Rückfrage mit Auswahloptionen zurück. Andernfalls sucht er im Katalog und filtert die Treffer nach gewünschten Genres, ausgeschlossenen Genres und ausgeschlossenen IDs. Der Modellmodus erzeugt daraus einen strukturierten Entwurf. Der Mock-Modus erstellt den Entwurf deterministisch. Der Abschlussknoten prüft die IDs gegen die Treffer und übernimmt Titel und Genres aus dem Katalog. Die Oberfläche zeigt den freigegebenen Text in Filmkarten an.

## RAG-Aufbereitung

Der Import liest die MovieLens-Spalten `movieId`, `title` und `genres`. Jede kompakte Filmzeile bildet ein semantisches Dokument. Ein vorhandenes Erscheinungsjahr wird als Metadatum aus dem Titel übernommen. `sentence-transformers/all-MiniLM-L6-v2` erzeugt lokale Embeddings. Chroma speichert die Vektoren und Metadaten unter `data/vectorstore/`. Ein erneuter Import derselben CSV verwendet die gespeicherten IDs und überspringt unveränderte Dokumente. Bei einem Wechsel auf einen anderen Datensatz kann für einen separaten Index ein neues Speicherverzeichnis verwendet werden. Die Suche liefert bis zu 40 Kandidaten vor den regelbasierten Filtern.

## Designmuster und Begründung

| Muster | Einsatz und Begründung |
|---|---|
| Zustandsbasierter Single-Agent-Workflow | Ein Graph koordiniert Prüfen, Nachfragen, Suchen und Antworten. Bedingte Übergänge beenden einen Zug früh, wenn eine Rückfrage genügt oder eine Eingabe abgelehnt wird. |
| Retrieval-Augmented Generation | Die Suche liefert dem Chatmodell konkrete Film-IDs und Genres als Evidenz. Dadurch kann die Anwendung jeden empfohlenen Eintrag gegen den Katalog prüfen. |
| Checkpointing | LangGraph speichert Nachrichten und strukturierte Präferenzen pro Thread. Das ist für temporäre Chat-Sitzungen ausreichend und benötigt keine Profildatenbank. |
| Strukturierter Entwurf mit Validierung | Die Ausgabe des Modells wird als Pydantic-Schema verarbeitet. Die abschließende Prüfung begrenzt die Veröffentlichung auf abgerufene Filme und erzeugt das gemeinsame Antwortformat für API und UI. |

## Grenzen und Überprüfung

Die regelbasierte Erkennung deckt bekannte Genres und explizite Ausschlüsse ab. Die Prüfung verifiziert Katalog-IDs, Titel und angezeigte Genres. Die inhaltliche Richtigkeit jeder freien Modellbegründung ist nicht separat verifiziert. `MemorySaver` hält den Zustand im Prozess, daher startet ein Serverneustart mit leeren Sitzungen.

Die Tests decken den ersten Import mit einem temporären Chroma-Index und Test-Embeddings sowie mehrere Chat-Züge mit Testkatalog und simulierten Empfehlungen ab. Für die Demo ist ein Durchlauf mit dem gewählten MovieLens-Datensatz, lokalem Embedding-Modell und echtem Chatmodell vorgesehen.
