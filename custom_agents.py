import os
import asyncio
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm # For multi-model support
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types # For creating message Content/Parts
from dotenv import load_dotenv


import warnings
# Ignore all warnings
warnings.filterwarnings("ignore")


import logging
logging.basicConfig(level=logging.ERROR)
print("Libraries imported.")

# --- Load Environment Variables ---
load_dotenv()


# @title Configure API Keys (Replace with your actual keys!)


# --- IMPORTANT: Replace placeholders with your real API keys ---


# Gemini API Key (Get from Google AI Studio: https://aistudio.google.com/app/apikey)
# os.environ["GOOGLE_API_KEY"] = "" # <--- MUST DO - REPLACE



# --- Verify Keys (Optional Check) ---
print("API Keys Set:")
print(f"Google API Key set: {'Yes' if os.environ.get('GOOGLE_API_KEY') and os.environ['GOOGLE_API_KEY'] != 'YOUR_GOOGLE_API_KEY' else 'No (REPLACE PLACEHOLDER!)'}")


# Configure ADK to use API keys directly (not Vertex AI for this multi-model setup)
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"


# --- Define Model Constants for easier use ---


# More supported models can be referenced here: https://ai.google.dev/gemini-api/docs/models#model-variations
MODEL_GEMINI_2_5_FLASH = "gemini-2.5-flash"
print("\nEnvironment configured.")


# @title Define the get_weather Tool
def get_weather(city: str) -> dict:
   """Retrieves the current weather report for a specified city.


   Args:
       city (str): The name of the city (e.g., "New York", "London", "Tokyo").


   Returns:
       dict: A dictionary containing the weather information.
             Includes a 'status' key ('success' or 'error').
             If 'success', includes a 'report' key with weather details.
             If 'error', includes an 'error_message' key.
   """
   print(f"--- Tool: get_weather called for city: {city} ---") # Log tool execution
   city_normalized = city.lower().replace(" ", "") # Basic normalization


   # Mock weather data
   mock_weather_db = {
       "newyork": {"status": "success", "report": "The weather in New York is sunny with a temperature of 25°C."},
       "london": {"status": "success", "report": "It's cloudy in London with a temperature of 15°C."},
       "tokyo": {"status": "success", "report": "Tokyo is experiencing light rain and a temperature of 18°C."},
   }


   if city_normalized in mock_weather_db:
       return mock_weather_db[city_normalized]
   else:
       return {"status": "error", "error_message": f"Sorry, I don't have weather information for '{city}'."}


# Example tool usage (optional test)
print(get_weather("New York"))
print(get_weather("Paris"))


# tool to get flight status
# @title Define the get_flight_status Tool
def get_flight_status(flight_number: str) -> dict:
   """Retrieves the current status of a specified flight.


   Args:
       flight_number (str): The flight number (e.g., "AI202", "BA118", "EK501").


   Returns:
       dict: A dictionary containing flight status information.
             Includes 'status' key ('success' or 'error').
             If 'success', includes flight details:
                 - airline
                 - departure
                 - arrival
                 - current_status
             If 'error', includes an 'error_message' key.
   """
   print(f"--- Tool: get_flight_status called for flight: {flight_number} ---")


   # Normalize input
   flight_normalized = flight_number.upper().replace(" ", "")


   # Mock database of flight statuses
   mock_flight_db = {
       "AI202": {
           "status": "success",
           "airline": "Air India",
           "departure": "Delhi (DEL)",
           "arrival": "Bengaluru (BLR)",
           "current_status": "Departed - On Time"
       },
       "BA118": {
           "status": "success",
           "airline": "British Airways",
           "departure": "Mumbai (BOM)",
           "arrival": "London Heathrow (LHR)",
           "current_status": "Delayed by 45 mins"
       },
       "EK501": {
           "status": "success",
           "airline": "Emirates",
           "departure": "Hyderabad (HYD)",
           "arrival": "Dubai (DXB)",
           "current_status": "Boarding"
       },
   }


   if flight_normalized in mock_flight_db:
       return mock_flight_db[flight_normalized]
   else:
       return {
           "status": "error",
           "error_message": f"Sorry, no flight data found for '{flight_number}'."
       }
# Example usage
print(get_flight_status("AI202"))
print(get_flight_status("QR404"))  # Flight not found


# @title Define the Weather Agent
# Use one of the model constants defined earlier
AGENT_MODEL = MODEL_GEMINI_2_5_FLASH # Starting with Gemini


weather_agent = Agent(
   name="weather_agent_v1",
   model=AGENT_MODEL, # Can be a string for Gemini or a LiteLlm object
   description="Provides weather information for specific cities.",
   instruction="You are a helpful weather and flight status assistant. "
               "When the user asks for the weather in a specific city, "
               "use the 'get_weather' tool to find the information. "
               "When the user asks for the flight status of a specific flight, "
               "use the 'get_flight_status' tool to find the information. "
               "If the tool returns an error, inform the user politely. "
               "If the tool is successful, present the weather report clearly.",
   tools=[get_weather, get_flight_status], # Pass the function directly
)


print(f"Agent '{weather_agent.name}' created using model '{AGENT_MODEL}'.")






# @title Setup Session Service and Runner


# --- Session Management ---
# Key Concept: SessionService stores conversation history & state.
# InMemorySessionService is simple, non-persistent storage for this tutorial.
session_service = InMemorySessionService()


# Define constants for identifying the interaction context
APP_NAME = "weather_tutorial_app"
USER_ID = "user_1"
SESSION_ID = "session_001" # Using a fixed ID for simplicity


async def init_session(app_name:str,user_id:str,session_id:str) -> InMemorySessionService:
   session = await session_service.create_session(
       app_name=app_name,
       user_id=user_id,
       session_id=session_id
   )
   print(f"Session created: App='{app_name}', User='{user_id}', Session='{session_id}'")
   return session


session = asyncio.run(init_session(APP_NAME,USER_ID,SESSION_ID))


# --- Runner ---
# Key Concept: Runner orchestrates the agent execution loop.
runner = Runner(
   agent=weather_agent, # The agent we want to run
   app_name=APP_NAME,   # Associates runs with our app
   session_service=session_service # Uses our session manager
)
print(f"Runner created for agent '{runner.agent.name}'.")




# @title Define Agent Interaction Function
async def call_agent_async(query: str, runner, user_id, session_id):
 """Sends a query to the agent and prints the final response."""
 print(f"\n>>> User Query: {query}")


 # Prepare the user's message in ADK format
 content = types.Content(role='user', parts=[types.Part(text=query)])


 final_response_text = "Agent did not produce a final response." # Default


 # Key Concept: run_async executes the agent logic and yields Events.
 # We iterate through events to find the final answer.
 async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
     # You can uncomment the line below to see *all* events during execution
     print(f"  [Event] Author: {event.author}, Type: {type(event).__name__}, Final: {event.is_final_response()}, Content: {event.content}")


     # Key Concept: is_final_response() marks the concluding message for the turn.
     if event.is_final_response():
         if event.content and event.content.parts:
            # Assuming text response in the first part
            final_response_text = event.content.parts[0].text
         elif event.actions and event.actions.escalate: # Handle potential errors/escalations
            final_response_text = f"Agent escalated: {event.error_message or 'No specific message.'}"
         # Add more checks here if needed (e.g., specific error codes)
         break # Stop processing events once the final response is found


 print(f"<<< Agent Response: {final_response_text}")


# @title Run the Initial Conversation


# We need an async function to await our interaction helper
async def run_conversation():
   await call_agent_async("What is the weather like in London?",
                                      runner=runner,
                                      user_id=USER_ID,
                                      session_id=SESSION_ID)


   await call_agent_async("How about Paris?",
                                      runner=runner,
                                      user_id=USER_ID,
                                      session_id=SESSION_ID) # Expecting the tool's error message


   await call_agent_async("Tell me the weather in New York",
                                      runner=runner,
                                      user_id=USER_ID,
                                      session_id=SESSION_ID)
  
   await call_agent_async("Get the flight status of AI202",
                                      runner=runner,
                                      user_id=USER_ID,
                                      session_id=SESSION_ID)


# Uncomment the following lines if running as a standard Python script (.py file):
if __name__ == "__main__":
   try:
       asyncio.run(run_conversation())
   except Exception as e:
       print(f"An error occurred: {e}")