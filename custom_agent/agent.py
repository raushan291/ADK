from google.adk.agents.llm_agent import Agent
from google.adk.tools import FunctionTool
from langchain_chroma import Chroma
from google import genai
from langchain_core.embeddings import Embeddings

class GeminiEmbeddings(Embeddings):
    def __init__(self, model="gemini-embedding-001"):
        self.client = genai.Client()
        self.model = model

    def embed_documents(self, texts):
        response = self.client.models.embed_content(
            model=self.model,
            contents=texts
        )
        return [e.values for e in response.embeddings]

    def embed_query(self, text):
        response = self.client.models.embed_content(
            model=self.model,
            contents=[text]
        )
        return response.embeddings[0].values


def retrieve_info(query: str) -> str:
   """Search for info related to genai course"""
   try:
       embeddings = GeminiEmbeddings()
       vector_store = Chroma(
           collection_name="genai_info",
           embedding_function=embeddings,
           persist_directory="./chroma_genai",
       )
       retriever = vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 3})


       print(f"Querying retrieve_context with: {query}")
       print("--------------------------------------------------------------")
       results = retriever.invoke(query)
       print(f"Retrieved documents: {len(results)} matches found")
       for i, doc in enumerate(results):
           print(f"Document {i + 1}: {doc.page_content[:100]}...")


       print("--------------------------------------------------------------")


       content = "\n".join([doc.page_content for doc in results])
       if not content:
           print(f"No content retrieved for query: {query}")
           return f"No reviews found for '{query}'."


       print("--------------------------------------------------------------")
       print(f"Returning content: {content[:200]}...")
       return content
   except Exception as e:
       print(f"Error in retrieve_context: {e}")
       return f"Error retrieving reviews for '{query}'. Please try again."


file_tool_instance = FunctionTool(func=retrieve_info)


root_agent = Agent(
  model='gemini-2.5-flash',
  name='root_agent',
  description='A helpful assistant for user questions, with rag capability',
  instruction=(
      'You are an custom ai assistant that answers queries for genai course '
      'you MUST use the "retrieve_info" tool and provide the exact info about genai course'
  ),
  tools=[file_tool_instance]
)
