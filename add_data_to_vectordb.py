from dotenv import load_dotenv
load_dotenv()
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from google import genai
from langchain_core.embeddings import Embeddings

client = genai.Client()


loader = WebBaseLoader(
 web_paths=["https://docs.cloud.google.com/vertex-ai/generative-ai/docs?authuser=5&hl=en"]
)
docs = loader.load()


text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
all_splits = text_splitter.split_documents(docs)


print(f"Total chunks: {len(all_splits)}")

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

embeddings = GeminiEmbeddings()

vectorstore = Chroma(collection_name="genai_info", embedding_function=embeddings, persist_directory="./chroma_genai")
vectorstore.add_documents(documents=all_splits)

print("Stored chunks:", vectorstore._collection.count())  # Check total stored chunks
