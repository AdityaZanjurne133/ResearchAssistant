# 🔬 Research Assistant

**Turn a research question into a well-researched, structured article — backed by real sources and citations.**

Research Assistant is an LLM-powered application that automates the journey from a simple topic or question to a comprehensive, source-backed article. It combines web research, information synthesis, and AI-powered writing into a unified workflow, helping users explore topics and produce informative articles without manually navigating dozens of sources.

## 🎬 See It in Action

[![Research Assistant Demo](assets/demo_thumbnail.png)](https://drive.google.com/file/d/1ZCLuyiyDadig3Mwur8Jj_xUrgUsh-DdH/view?usp=sharing)

<!-- Replace this section with a GIF or video demonstrating the application. -->

<!-- Example: ![Research Assistant Demo](assets/demo.gif) -->

<!-- Alternatively, embed a YouTube demo: [![Research Assistant Demo](assets/demo-thumbnail.png)](YOUR_VIDEO_URL) -->

## 💡 Why Research Assistant?

Writing a well-researched article is more than generating paragraphs with an LLM. It involves discovering relevant sources, examining different perspectives, connecting information, and ensuring that claims can be traced back to their origins.

Research Assistant brings these steps together in an automated research-to-writing workflow.

**Give it a topic. Let it research. Get a structured article with citations.**

## ✨ Key Features

- 🌐 **Automated Web Research:** Searches the web to discover relevant information and gather supporting sources for a given topic.
- 🧠 **Multi-Perspective Research:** Employs multiple AI-generated analyst perspectives to explore a topic from different angles and uncover relevant insights.
- 🔍 **Intelligent Information Synthesis:** Analyzes and consolidates findings from multiple sources into coherent, well-structured content.
- 📚 **Source-Backed Writing:** Integrates citations into generated articles, enabling readers to trace claims back to their original sources.
- 📄 **PDF Export:** Export generated research articles as downloadable PDF documents.
- 🗂️ **Research History:** Maintains a history of previously generated articles, allowing users to revisit their research whenever needed.
<!-- - ✅ **Citation Validation:** Includes a validation step to improve citation accuracy and ensure that generated content is appropriately supported. -->
<!-- - 📝 **Structured Article Generation:** Produces readable articles with logical sections, headings, and paragraphs. -->
<!-- - 💬 **Interactive Interface:** Provides a Streamlit-based interface for initiating and following the research workflow. -->

## ⚙️ How It Works

The architecture of Research Assistant is inspired by the research paper [Assisting in Writing Wikipedia-like Articles From Scratch with Large Language Models](https://arxiv.org/pdf/2402.14207).

At its core, the paper proposes a framework for generating comprehensive, source-grounded articles through a multi-perspective research process. It creates multiple analyst personas, each of which independently interviews an expert persona to investigate the topic from a different perspective. These parallel interviews produce transcripts containing diverse insights and supporting information, which are subsequently synthesized to generate the individual paragraphs of the final article.

Research Assistant builds upon this approach to automate the research-to-writing process, leveraging LLMs to coordinate research, synthesize findings, and generate citation-backed articles.

![STORM Paper](assets/STORM_PAPER.png)

## 🛠️ Technology Stack

| Component | Technology / Platform |
|---|---|
| Programming Language | Python |
| LLM Orchestration | LangGraph |
| LLM Integration | LangChain |
| LLM APIs | DeepInfra / Groq |
| Web Search | Tavily |
| User Interface | Streamlit |
| Data Validation | Pydantic |

## 📁 Project Structure

```text
ResearchAssistant/
├── assets/
│   ├── DejaVuSans-Bold.ttf
│   ├── DejaVuSans-BoldOblique.ttf
│   ├── DejaVuSans-Oblique.ttf
│   ├── DejaVuSans.ttf
│   ├── STORM_PAPER.png
│   └── demo_thumbnail.png
├── src/
│   ├── graphs/
│   │   ├── analysts.py
│   │   ├── interview.py
│   │   └── research.py
│   ├── nodes/
│   │   ├── analysts.py
│   │   ├── interview.py
│   │   └── research.py
│   ├── prompts/
│   │   ├── analysts.py
│   │   ├── interview.py
│   │   └── research.py
│   ├── schemas/
│   │   ├── analysts.py
│   │   ├── interview.py
│   │   └── research.py
│   ├── tools/
│   │   ├── analysts.py
│   │   ├── interview.py
│   │   └── research.py
│   ├── __init__.py
│   ├── config.py
│   ├── history.py
│   ├── output_validation.py
│   ├── pdf_export.py
│   └── utils.py
├── .gitignore
├── .python-version
├── app.py
├── launch.py
├── LICENSE
├── pyproject.toml
├── README.md
├── requirements.txt
└── uv.lock
```

## 🚀 Getting Started

### 📋 Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager (recommended)
- API keys for the LLM providers and web search service.

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/AdityaZanjurne133/ResearchAssistant.git
cd ResearchAssistant
```

### 2️⃣ Install Dependencies

```bash
uv sync
```

This creates a virtual environment and installs the project dependencies specified in `pyproject.toml`. The committed `uv.lock` file ensures reproducible dependency installations.

### 3️⃣ Configure Environment Variables

Create a `.env` file in the project root:

```env
TAVILY_API_KEY=your_tavily_api_key
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_api_key
BASE_PROJECT_PATH=absolute_path_to_project_directory
DEEPINFRA_API_KEY=deepinfra_api_key
```

Replace the placeholders with your respective API keys and project directory path.

### 4️⃣ Launch the Application

```bash
uv run streamlit run app.py
```

Alternatively, activate the virtual environment and launch Streamlit:

```bash
source .venv/bin/activate
streamlit run app.py
```

## 📖 Usage

1. 🚀 Launch the application.
2. 💬 Enter a research topic or question.
3. 🌐 Let the research workflow gather and analyze relevant information.
4. 🧠 The application synthesizes its findings and generates a structured article.
5. 📚 Review the generated article and follow its citations to explore the underlying sources.

## 🗺️ Roadmap

- [ ] **Evaluation**
  - Generate test cases to evaluate the Research Assistant on:
    - Faithfulness: Whether generated claims are supported by the provided context.
    - Answer relevancy: Whether the generated answer addresses the user's question.
    - Context precision: Whether the retrieved context contains relevant information.
    - Context recall: Whether the retrieved context contains the information needed to answer.

- [ ] **Asynchronous Production Monitoring**
  - Track which sources support individual generated claims.
  - Log retrieved contexts and generated outputs with appropriate data retention controls.
  - Run faithfulness evaluations asynchronously on a sampled percentage of production outputs.
  - Set up alerts when faithfulness scores begin to deteriorate.

- [ ] Support different article formats, lengths, and writing styles.
- [ ] Enable Markdown export.
- [ ] Introduce iterative research to identify and fill information gaps.

## 📄 License

This project is available under the terms specified in the repository's license file.

---

**👨‍💻 Developed by [Aditya Zanjurne](https://github.com/AdityaZanjurne133)**