import os
from google.adk.agents.llm_agent import Agent
from google.adk.tools import FunctionTool
from google.adk.models.lite_llm import LiteLlm

from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPServerParams


def create_file(filename: str) -> str:
   """
   Creates a new, empty file with the specified name in the current directory.
  
   Args:
       filename: The name of the file to create (e.g., 'file1.txt').
      
   Returns:
       A success or error message confirming the file status.
   """
   try:
       if os.path.exists(filename):
           return f"Error: File '{filename}' already exists. No action taken."
       else:
           with open(filename, "w") as f:
               pass
           return f"Successfully created empty file: '{os.path.abspath(filename)}'."
  
   except Exception as e:
       return f"Error creating file '{filename}': {e}"


def delete_file(filename: str) -> str:
   """
   Deletes a file from the current directory.


   Args:
       filename: The name of the file to delete.


   Returns:
       A message confirming success or describing the error.
   """
   try:
       if not os.path.isfile(filename):
           return f"Error: File '{filename}' does not exist."
      
       os.remove(filename)
       return f"Successfully deleted file: '{os.path.abspath(filename)}'."
  
   except Exception as e:
       return f"Error deleting file '{filename}': {e}"


def delete_folder(folder_name: str) -> str:
   """
   Deletes a folder from the current directory (only if it is empty).


   Args:
       folder_name: The folder to delete.


   Returns:
       A message confirming success or describing the error.
   """
   try:
       if not os.path.isdir(folder_name):
           return f"Error: Folder '{folder_name}' does not exist."
      
       os.rmdir(folder_name)  # Only deletes empty folders
       return f"Successfully deleted folder: '{os.path.abspath(folder_name)}'."
  
   except Exception as e:
       return f"Error deleting folder '{folder_name}': {e}"


def list_all_files(folder_path: str) -> str:
   """
   Lists all files and folders in the specified folder path.


   Returns:
       A formatted string containing all entries or an error message.
   """
   try:
       items = os.listdir(folder_path)
      
       if not items:
           return f"The folder '{folder_path}' is empty."



       result = f"Contents of folder '{folder_path}':\n"
       for name in items:
           path = os.path.abspath(os.path.join(folder_path, name))
           if os.path.isdir(path):
               result += f"[DIR]  {path}\n"
           else:
               result += f"[FILE] {path}\n"
      
       return result.strip()
  
   except Exception as e:
       return f"Error listing directory contents: {e}"


file_tool_instance = FunctionTool(func=create_file)
delete_file_tool_instance = FunctionTool(func=delete_file)
delete_folder_tool_instance = FunctionTool(func=delete_folder)
list_files_tool_instance = FunctionTool(func=list_all_files)



root_agent = Agent(
   # model='gemini-2.5-flash',
   model=LiteLlm(model="groq/llama-3.1-8b-instant"),
   name='file_management_agent',
   description='A helpful assistant for user questions, with file creation capability.',
   instruction=(
        "You are a file management assistant.\n"
        "Use tools for ALL file system operations.\n"
        "Choose the correct tool: create_file, delete_file, delete_folder, list_files.\n"
        "Never simulate actions in text.\n"
        "Pass exact names/paths.\n"
        "If unclear, ask. If impossible, say so."
    ),
   tools=[file_tool_instance, delete_file_tool_instance, delete_folder_tool_instance, list_files_tool_instance]
)


from pydantic import BaseModel
class MailOutput(BaseModel):
   subject: str
   body: str


root_agent = Agent(
    model=LiteLlm(model="groq/llama-3.1-8b-instant"),
    name='mail_agent',
    description='A helpful assistant for writing mails',
    instruction=(
        "Generate an email.\n"
        "Return ONLY structured output using the schema.\n"
        "Fill exactly these fields:\n"
        "- subject: email subject line\n"
        "- body: full email content\n"
        "Do not include name or description.\n"
        "Do not output plain text."
    ),
    output_schema=MailOutput,
    tools=[]
)


TARGET_FOLDER_PATH = "."

root_agent = Agent(
    model=LiteLlm(model="groq/llama-3.1-8b-instant"),
    name="filesystem_assistant_agent",
    instruction="Help the user manage their files. You can list files, read files, etc.",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params = StdioServerParameters(
                    command='npx',
                    args=[
                        "-y",
                        "@modelcontextprotocol/server-filesystem",
                        os.path.abspath(TARGET_FOLDER_PATH),
                    ],
                ),
            ),
        )
    ],
)



from dotenv import load_dotenv
load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
root_agent = Agent(
  model='gemini-2.5-flash',
  name="github_agent",
  instruction="Help users interact with GitHub repos",
  tools=[
      McpToolset(
          connection_params=StdioConnectionParams(
               server_params = StdioServerParameters(
                   command='npx',
                   args=[
                       "-y",
                       "@modelcontextprotocol/server-github",
                   ],
                   env={
                       "GITHUB_PERSONAL_ACCESS_TOKEN": GITHUB_TOKEN
                   }
               ),
           ),
      )
  ],
)


PATH_TO_YOUR_MCP_SERVER_SCRIPT = "./mcp_server.py"


root_agent = Agent(
   model='gemini-2.5-flash',
   name='web_reader_mcp_client_agent',
   instruction="Use the 'load_web_page' tool to fetch content from a URL provided by the user.",
   tools=[
       McpToolset(
           connection_params=StdioConnectionParams(
               server_params = StdioServerParameters(
                   command='python', # Command to run your MCP server script
                   args=[PATH_TO_YOUR_MCP_SERVER_SCRIPT], # Argument is the path to the script
               )
           )
           # tool_filter=['load_web_page'] # Optional: ensure only specific tools are loaded
       )
   ],
)


# Built-in Tools:

# Google Search Tool

import os
from google.adk.agents.llm_agent import Agent
from google.adk.tools import google_search


root_agent = Agent(
   model="gemini-2.5-flash",
   name="google_search_agent",
   description="Agent to answer questions using Google Search.",
   instruction="I can answer your questions by searching the internet. Just ask me anything!",
   tools=[google_search]  # Add the Google Search tool to the agent's toolkit,
)

# Third-party API Tool (e.g., GitHub API, Tavily API, etc.)

# Github

import os
from google.adk.agents.llm_agent import Agent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPServerParams


from dotenv import load_dotenv
load_dotenv()


GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
root_agent = Agent(
  model='gemini-2.5-flash',
  name="github_agent",
  instruction="Help users get information from GitHub",
  tools=[
      McpToolset(
          connection_params=StreamableHTTPServerParams(
              url="https://api.githubcopilot.com/mcp/",
              headers={
                  "Authorization": f"Bearer {GITHUB_TOKEN}",
                  "X-MCP-Toolsets": "all",
                  "X-MCP-Readonly": "true"
              },
          ),
      )
  ],
)



# Tavily

import os
from google.adk.agents import Agent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from dotenv import load_dotenv


load_dotenv()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")


root_agent = Agent(
   model="gemini-2.5-flash",
   name="tavily_agent",
   instruction="Help users get information from Tavily",
   tools=[
       McpToolset(
           connection_params=StdioConnectionParams(
               server_params = StdioServerParameters(
                   command="npx",
                   args=[
                       "-y",
                       "tavily-mcp@latest",
                   ],
                   env={
                       "TAVILY_API_KEY": TAVILY_API_KEY,
                   }
               ),
               timeout=30,
           ),
       )
   ],
)
