# KnowledgeDesk AI — ગુજરાતી અભ્યાસ માર્ગદર્શિકા

## Step-by-step

1. app/main.py માં FastAPI endpoints અને Pydantic request models સમજવા.
2. app/retrieval.py માં chunk_text() document ને નાના overlapping passages માં વહેંચે છે.
3. tokens() text ને lowercase words માં ફેરવે છે અને કેટલાક સામાન્ય English શબ્દો છોડે છે.
4. retrieve() BM25-style relevance score ગણે છે. સૌથી relevant passages ને citations મળે છે.
5. Local mode માં LLM વપરાતું નથી; matching passages સીધા દેખાય છે.
6. app/provider.py માં optional OpenAI Responses API ને question અને passages મોકલાય છે. API key માત્ર environment variable માં રાખવી.
7. tests/test_app.py માં mock provider નો test real API call વગર થાય છે.

## Laravel થી Python

| Laravel / PHP | Python |
| --- | --- |
| Http::post() | urllib.request |
| Request validation | Pydantic |
| DB transaction | sqlite3 |
| Service class | app/provider.py module |
| PHPUnit mocks | unittest.mock.patch |

અભ્યાસ માટે જાતે keyword stemming અથવા source relevance સુધારો. સમજો કે real RAG માં embeddings, vector database અને reranking પણ ઉમેરી શકાય છે. Portfolio માં AI-assisted project તરીકે રજૂ કરો અને local mode તથા OpenAI mode નો તફાવત interview માં સમજાવો.
