# Article Writer

**An LLM-powered research and article generation application that transforms user queries into well-researched, structured articles backed by web sources and citations.**

Article Writer automates the process of researching a topic and producing an informative article. Given a user query, the application searches the web for relevant information, gathers supporting sources, and leverages Large Language Models (LLMs) to synthesize the findings into a coherent article with citations.

## Overview

Writing a well-researched article involves more than generating text. It requires gathering information from reliable sources, exploring different perspectives, synthesizing findings, and ensuring that claims are properly attributed.

Article Writer aims to streamline this process through an LLM-powered research workflow.

The application takes a topic or question from the user and:

1. **Researches the topic:** Searches the web to identify relevant sources and gather supporting information.
2. **Synthesizes information:** Uses LLMs to analyze and consolidate information from retrieved sources.
3. **Generates an article:** Produces a structured, readable article based on the gathered research.
4. **Provides citations:** Includes source references within the generated article, allowing readers to trace information back to its original sources.

## Features

- **Automated Web Research:** Retrieves relevant information from web sources based on user queries.
- **LLM-Powered Content Generation:** Uses Large Language Models to synthesize research findings and generate articles.
- **Source-Backed Writing:** Incorporates citations into the generated content to improve transparency and traceability.
- **Structured Articles:** Generates coherent articles with appropriate headings, paragraphs, and organization.
- **Interactive Interface:** Provides a chat-based interface for submitting research topics and receiving generated articles.

## Architecture

The application follows a research-to-writing workflow:

```mermaid
flowchart TD
    A[User Query] --> B[Research Workflow]
    B --> C[Web Search]
    C --> D[Information Extraction]
    D --> E[LLM-powered Synthesis]
    E --> F[Article Generation]
    F --> G[Inline Citations]
    G --> H[Generated Article]
```

## Tech Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| LLM Orchestration | LangGraph |
| LLM Integration | LangChain |
| Language Models | Groq / Google Gemini |
| Web Search | Tavily |
| User Interface | Streamlit |
| Data Validation | Pydantic |

## Getting Started

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager (recommended)
- API keys for the LLM providers and web search service.

### Installation

1. Clone the repository:

```bash
git clone https://github.com/AdityaZanjurne133/ArticleWriter.git
cd ArticleWriter
```

2. Install project dependencies using uv:

```bash
uv sync
```

This creates a virtual environment (if one doesn't already exist) and installs the dependencies specified in `pyproject.toml`, using `uv.lock` to ensure reproducible installations.

### Environment Variables

Create a `.env` file in the project root:

```env
TAVILY_API_KEY=your_tavily_api_key
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_api_key
BASE_PROJECT_PATH=your_base_project_path(including ArticleWriter folder)
```

### Running the Application

Activate the virtual environment:

```bash
source .venv/bin/activate
```

Run the Streamlit application:

```bash
streamlit run app.py
```

Alternatively, you can run the application directly using `uv run`, without explicitly activating the virtual environment.

## Usage

1. Launch the application.
2. Enter a topic or research question in the chat interface.
3. The application searches the web for relevant information.
4. Retrieved information is processed and synthesized using LLMs.
5. An article is generated with citations referencing the sources used during research.

## Future Improvements

- [ ] History of all the previously researched topics.
- [ ] Improve source relevance and retrieval quality.
- [ ] Introduce source credibility and reliability assessment.
- [ ] Validate the alignment of generated content with sources using another model.
- [ ] Support different article formats, lengths, and writing styles.
- [ ] Enable article export in Markdown and PDF formats.
- [ ] Introduce iterative research to identify and fill information gaps.

## License

This project is currently available under the terms specified in the repository's license file.

---

**Author:** [Aditya Zanjurne](https://github.com/AdityaZanjurne133)