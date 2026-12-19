# AEGIS Knowledge System

### Evidence-Grounded AI System for Technical Document Analysis

## 1. Project Overview

The AEGIS Knowledge System is an evidence-grounded question-answering application developed to extract, organize, retrieve and answer questions from technical engineering documents.

The system processes multiple document formats and converts the extracted information into a structured knowledge base called the **Intermediate Knowledge Representation (IKR)**.

It maintains source information and provenance for extracted records, supports component and alias resolution, identifies revision-related changes, and provides answers with supporting evidence.

When sufficient evidence is unavailable, the system reports insufficient evidence instead of generating an unsupported answer.

## 2. Key Features

- **Multi-format document extraction:** Supports PDF, DOCX, HTML, PPTX, JSON, Excel and image files.
- **OCR processing:** Uses OCR for scanned document pages and images when ordinary text extraction is unavailable or insufficient.
- **Unified extraction pipeline:** Combines extraction results into a consistent structure.
- **Intermediate Knowledge Representation (IKR):** Stores structured records with source information and provenance. Some records are extracted text statements or fragments rather than fully interpreted technical facts.
- **Diagram interpretation:** Includes 13 manually interpreted component relationships from engineering diagrams. These relationships were not automatically detected by the system.
- **Entity and alias resolution:** Maps known component names and aliases to canonical identifiers.
- **Revision analysis:** Records engineering changes and revision-related findings.
- **Evidence retrieval:** Retrieves potentially relevant records using keyword matching, component information and relevance scoring.
- **Question answering:** Generates evidence-grounded responses using deterministic rules.
- **Uncertainty handling:** Reports insufficient evidence when the available knowledge base cannot support an answer.
- **Streamlit interface:** Provides a web interface for submitting questions and reviewing answers and supporting evidence.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Backend implementation |
| Streamlit | Web application interface |
| PyMuPDF | PDF text extraction |
| openpyxl | Excel processing |
| python-docx | Word document extraction |
| BeautifulSoup4 | HTML extraction |
| python-pptx | PowerPoint extraction |
| Pillow | Image processing |
| pytesseract | Python integration for Tesseract OCR |
| Tesseract OCR | OCR engine |
| JSON / JSONL | Structured knowledge storage |

## 4. System Architecture

The application follows a modular processing architecture.

1. **Document ingestion:** Identifies and inventories the available input documents.
2. **Document extraction:** Extracts text, tables and available image information from supported formats.
3. **OCR processing:** Applies OCR selectively to scanned pages and images when ordinary text extraction is insufficient.
4. **Unified extraction:** Combines extraction results into a common structure.
5. **IKR construction:** Converts extracted information into structured Intermediate Knowledge Representation records.
6. **IKR validation:** Checks required fields, source information and record structure.
7. **Entity resolution:** Identifies component aliases and maps known references to canonical identifiers.
8. **Conflict and revision analysis:** Analyzes revision events and potential conflicting information.
9. **Evidence retrieval:** Searches the structured knowledge base for potentially relevant records.
10. **Question answering:** Generates responses using retrieved evidence and deterministic rules.
11. **User interface:** Displays answers, supporting records, source locations and uncertainty information.

For more detail, see the [Architecture Report](reports/architecture_report.md).

## 5. Intermediate Knowledge Representation (IKR)

The Intermediate Knowledge Representation stores extracted technical information as structured records.

Each record can include information such as:

- Fact identifier
- Entity identifier
- Attribute
- Value
- Source filename
- Source location
- Source document type
- Extraction method
- Document revision
- Effective date
- Evidence text
- Conflict status

The current knowledge base contains 531 original structured records and 13 additional manually interpreted diagram records. The 531 original records include text statements and extracted fragments; they should not all be understood as fully interpreted technical facts.

The system keeps the original knowledge records unchanged and stores manually interpreted diagram relationships separately.

## 6. Entity Resolution and Revision Analysis

Entity resolution maps known component aliases using the Component Register and available terminology references.

Examples include:

- Hydraulic Unit → HPU
- IV21 → IV-21
- PS04A → PS-04A

Unknown or ambiguous references are not automatically merged.

Revision analysis records engineering changes and identifies revision-related findings. Examples include the replacement of PS-04 with PS-04A and the change in the normal HPU discharge pressure setpoint from 180 bar to 200 bar.

The analysis distinguishes documented engineering revisions from possible contradictions. For example, a value that changes with an identified software revision is treated as version-scoped information rather than automatically treated as a contradiction. The analysis uses limited rule-based checks; it does not automatically resolve source authority or guarantee that every conflict has been identified.

Original knowledge records are preserved. Revision findings and conflict-analysis results are stored separately.

## 7. Question Answering Workflow

The question-answering process follows these stages:

1. Accept the user's question.
2. Retrieve potentially relevant knowledge records.
3. Check whether the retrieved evidence is relevant to the question.
4. Apply the implemented deterministic answer rules.
5. Generate an answer when the required evidence is available.
6. Return supporting fact identifiers and source information.
7. Report insufficient evidence when the required information is unavailable or cannot be retrieved reliably.

The current implementation uses keyword-based evidence retrieval, relevance scoring and deterministic answer-generation rules. It does not depend on an external LLM API or a vector database. JSON/JSONL files were used instead of a database because the supplied assessment dataset is small and file-based records are straightforward to inspect and process. An external LLM and vector database were not added to keep the prototype lightweight and its answer rules traceable; this also limits how well it handles questions outside the implemented rules. The system is not a general-purpose conversational AI model.

## 8. Evaluation Results

The system was evaluated using the 23 questions supplied with the assessment dataset.

### Latest Evaluation Summary

| Evaluation status | Number of questions |
|---|---:|
| Answered | 18 |
| Insufficient evidence | 5 |
| Total questions processed | 23 |

The five questions returning insufficient evidence are Q19, Q20, Q21, Q22 and Q23.

The `answered` status means that the system generated a response using its implemented evidence-based rules. It does not, by itself, establish that the response was independently verified as correct. Answer correctness and evidence quality have not been measured as separate quantitative metrics, so no overall accuracy percentage is reported.

An insufficient-evidence result may occur because the required information is absent from the supplied documents, because extraction did not capture it, or because the current retrieval process did not retrieve the relevant evidence.

The evaluation output is stored at:

`data/processed/initial_evaluation.json`

To run the evaluation:

```powershell
python -m src.evaluation.run_evaluation
```

## 9. Installation and Setup

### Prerequisites

- Python 3.12
- Git
- Tesseract OCR (required when running OCR extraction)

### Clone the Repository

```powershell
git clone https://github.com/anjanasatheesh791-anj/Aegis-Knowledge-System.git
cd Aegis-Knowledge-System
```

### Create a Virtual Environment

```powershell
python -m venv .venv
```

### Activate the Environment (Windows PowerShell)

```powershell
.venv\Scripts\Activate.ps1
```

### Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

Tesseract OCR must be installed separately on the computer used for OCR processing. Installing the Python dependencies alone does not install the Tesseract application.

### Assessment Dataset

The original assessment dataset and official evaluation questions PDF are not included in the public GitHub repository. They remain local to the development environment.

The processed knowledge files are included and are used by the current question-answering application. The original assessment documents are required to reproduce the complete extraction process from the beginning. The official evaluation questions PDF is required to reproduce the assessment evaluation from its original source.

## 10. Running the Application

From the project root, activate the virtual environment and run:

```powershell
python -m streamlit run ui/app.py
```

Open the application in your browser:

[http://localhost:8501](http://localhost:8501)

### Using the Application

1. Enter a technical question.
2. Select **Generate Answer**.
3. Review the generated response and its status.
4. Check the supporting evidence records.
5. Review the fact identifiers, source documents, source locations and extraction methods.
6. Review the uncertainty information when the system cannot establish an answer.

## 11. Project Structure

```text
Aegis-Knowledge-System/
|
├── data/
│   └── processed/
│       ├── knowledge_facts.jsonl
│       ├── diagram_facts.jsonl
│       ├── entity_resolution.jsonl
│       ├── revision_events.jsonl
│       ├── revision_findings.jsonl
│       ├── conflict_analysis.jsonl
│       ├── unified_extraction.jsonl
│       └── initial_evaluation.json
|
├── src/
│   ├── agent/
│   │   ├── evidence_retriever.py
│   │   └── qa_engine.py
│   |
│   ├── evaluation/
│   │   └── run_evaluation.py
│   |
│   ├── extraction/
│   │   ├── document_extractor.py
│   │   ├── excel_extractor.py
│   │   ├── image_extractor.py
│   │   ├── ocr_extractor.py
│   │   ├── other_format_extractor.py
│   │   ├── pdf_extractor.py
│   │   └── unified_extractor.py
│   |
│   ├── ingestion/
│   │   └── inventory.py
│   |
│   ├── knowledge/
│   │   ├── diagram_facts.py
│   │   ├── ikr_builder.py
│   │   ├── ikr_schema.py
│   │   └── validate_ikr.py
│   |
│   └── resolution/
│       ├── conflict_revision_analyser.py
│       └── entity_resolver.py
|
├── ui/
│   └── app.py
|
├── tests/
├── reports/
│   └── architecture_report.md
├── requirements.txt
├── README.md
└── .gitignore
```

## 12. Limitations, Information Loss and Confidence Analysis

- **Retrieval limitations:** Evidence retrieval currently relies on keyword matching and relevance scoring. It may return loosely related evidence or fail to retrieve a relevant record.
- **Deterministic question answering:** Answer generation uses implemented rules rather than a general-purpose language model. Questions outside those rules may return evidence without a complete answer.
- **OCR limitations:** OCR is used selectively when ordinary text extraction is insufficient. Scanned, skewed, low-contrast or noisy material can produce incorrect text or omissions. For example, OCR can confuse similar characters in component identifiers.
- **Layout and structure loss:** Text extraction may not preserve all table relationships, page layout, or the spatial connections shown in diagrams. Some extracted records are text fragments and do not represent complete technical relationships.
- **Diagram interpretation:** The 13 diagram relationships in the current knowledge base were manually interpreted. The system does not automatically detect diagram topology.
- **Source reliability:** Source filenames, locations and extraction information are retained. Some low-trust material is identified during processing, but the system does not implement a general automatic ranking of document authority. Source reliability must be considered when reviewing evidence.
- **Conflict and revision handling:** The current analysis uses limited rule-based checks. It distinguishes identified revision changes from potential same-scope disagreements where possible, but does not guarantee that all contradictions are detected or resolved.
- **Confidence and uncertainty:** The system reports answer status and supporting evidence. It does not calculate a calibrated, end-to-end numerical confidence score. No confidence percentage or extraction-loss percentage is claimed.
- **Missing information:** An insufficient-evidence response can mean that the information is absent from the supplied material, was missed during extraction, or was not retrieved by the current search method.
- **Operating system:** The project was developed and tested in a Windows environment using Python 3.12 and PowerShell. Linux and macOS execution have not been independently verified.

The separate architecture report is maintained at `reports/architecture_report.md`. The information-loss and confidence discussion is included in this README and the architecture report; no separate `loss_confidence_analysis.md` file is claimed here.

## 13. Future Enhancements

- Improve general-purpose evidence retrieval.
- Expand question understanding and answer generation.
- Improve automated document and diagram understanding.
- Improve evaluation coverage and evidence-quality assessment.
- Add document management and knowledge-base update capabilities.
- Extend the system to additional industrial engineering datasets.

## 14. Repository

GitHub:

[https://github.com/anjanasatheesh791-anj/Aegis-Knowledge-System](https://github.com/anjanasatheesh791-anj/Aegis-Knowledge-System)

---

**AEGIS Knowledge System**

Evidence-grounded technical document analysis and question answering.
