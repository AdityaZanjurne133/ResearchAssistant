
import os
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import RetryPolicy
# from groq import RateLimitError
from openai import RateLimitError
from langchain_google_genai.chat_models import GoogleAPIError

# Load environment variables
load_dotenv()

# Validate and load API keys
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
DEEPINFRA_API_KEY = os.getenv("DEEPINFRA_API_KEY")

llm = ChatOpenAI(
    # model="google/gemini-3.1-flash-lite",
    model="deepseek-ai/DeepSeek-V4-Pro",
    api_key=DEEPINFRA_API_KEY,
    base_url="https://api.deepinfra.com/v1/openai"
)

# Initialize LLMs
llm_20b = ChatGroq(
    model="openai/gpt-oss-120b"
)

# llm_120b = ChatGroq(
#     model="openai/gpt-oss-120b"
# )

llm_120b = llm

# llm_google = ChatGoogleGenerativeAI(
#     model="gemini-3.1-flash-lite",
#     temperature=0
# )

llm_google = ChatGroq(
    model="openai/gpt-oss-20b"
)

# llm_google = llm

# Initialize memory
memory = MemorySaver()

# Define the retry policy
retry_with_backoff = RetryPolicy(
    initial_interval=5,
    backoff_factor=2,
    max_interval=60,
    max_attempts=5,
    jitter=True,
    retry_on=(RateLimitError, GoogleAPIError)
)
