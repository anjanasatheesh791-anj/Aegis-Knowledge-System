# AEGIS Knowledge System – Architecture Report

## 1. Introduction

The AEGIS Knowledge System is an evidence-grounded question-answering application developed for analysing technical engineering documents.

The main objective is to extract information from different document formats, organize it into a structured knowledge base, retrieve relevant information and provide answers with supporting evidence.

The system uses the **Intermediate Knowledge Representation (IKR)** to store extracted records and maintain their source information. Some IKR records are extracted text statements or fragments; they are not all fully interpreted technical facts.

## 2. System Architecture

The application follows a modular architecture consisting of document ingestion, extraction, knowledge construction, entity resolution, revision analysis, evidence retrieval, question answering and a Streamlit interface.

### Architecture Flow

```text
Technical Documents
        |
        v
Document Ingestion
        |
        v
Multi-format Extraction
        |
        v
Selective OCR (when needed)
        |
        v
Unified Extraction
        |
        v
Intermediate Knowledge Representation
        |
        v
IKR Validation
        |
        +-----------------------+
        |                       |
        v                       v
Entity Resolution       Revision Analysis
        |                       |
        +-----------+-----------+
                    |
                    v
             Evidence Retrieval
                    |
                    v
               QA Engine
                    |
                    v
              Streamlit UI
                    |
                    v
          Answer and Supporting Evidence
```

## 3. Major System Modules

### 3.1 Document Ingestion

The ingestion module identifies the documents available in the supplied dataset and creates an inventory.

Implementation:
- `src/ingestion/inventory.py`

### 3.2 Document Extraction

The extraction layer processes multiple document formats, including PDF, DOCX, HTML, PPTX, JSON, XLSX and PNG images.

Ordinary text and structured-data extraction is used where suitable. OCR is applied selectively to scanned document pages and images when ordinary text extraction is unavailable or insufficient; it is not run on every document.

The implementation is divided into format-specific extraction modules.

Files:
- `src/extraction/pdf_extractor.py`
- `src/extraction/document_extractor.py`
- `src/extraction/excel_extractor.py`
- `src/extraction/other_format_extractor.py`
- `src/extraction/image_extractor.py`
- `src/extraction/ocr_extractor.py`
- `src/extraction/unified_extractor.py`

### 3.3 OCR Processing

OCR is used for scanned pages and images where ordinary text extraction does not provide the required text. The implementation uses Tesseract OCR through the Python `pytesseract` package.

OCR output is retained with source information and an extraction-method label. OCR can contain recognition errors, especially in low-quality scans, rotated text, tables and component identifiers. OCR output is therefore treated as extracted evidence that may require checking, not as guaranteed error-free text.

### 3.4 Intermediate Knowledge Representation

The IKR builder converts extraction output into structured records.

Each record can include:

- Fact ID
- Entity ID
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

The current knowledge base contains 531 original records. These include headings, text statements and extracted fragments as well as more structured values; not every record expresses a complete, semantically interpreted technical fact. An additional 13 manually interpreted diagram relationships are stored separately.

Implementation:
- `src/knowledge/ikr_builder.py`
- `src/knowledge/ikr_schema.py`
- `src/knowledge/validate_ikr.py`

### 3.5 Diagram Interpretation

Important component relationships were interpreted manually from the supplied hydraulic and wiring diagrams.

The resulting relationships are stored in:

- `src/knowledge/diagram_facts.py`
- `data/processed/diagram_facts.jsonl`

These records use the extraction method `manual` and preserve the source document, page and evidence description.

The current system does not automatically detect all diagram connections or recover diagram topology. The 13 stored relationships are manual interpretations and should be described as such.

### 3.6 Entity and Alias Resolution

The entity-resolution module identifies known component names and aliases using the Component Register and available terminology references.

Examples include:

- Hydraulic Unit → HPU
- IV21 → IV-21
- PS04A → PS-04A

Unknown or ambiguous references are not automatically merged. Original fact records are preserved; entity resolution is maintained as a separate mapping or mention-resolution output.

Implementation:
- `src/resolution/entity_resolver.py`

Outputs:
- `data/processed/entity_resolution.jsonl`
- `data/processed/entity_resolution_summary.json`

### 3.7 Conflict and Revision Analysis

The revision-analysis module identifies documented revision events and records revision-related findings. An identified engineering revision is different from a genuine contradiction: when two values apply to different documented software revisions or effective periods, they are treated as version-scoped information. A possible contradiction is a disagreement between facts that appear to refer to the same entity, attribute and applicable scope.

The analysis includes the replacement of PS-04 with PS-04A and the change in normal HPU discharge pressure from 180 bar to 200 bar. It also records the ECN-1058 documentation correction, which changed the sensor reference used in the Alarm A17 description without changing the alarm threshold logic.

Original knowledge records are preserved. Revision events, findings and conflict-analysis outputs are stored separately rather than overwriting earlier facts.

The current checks are limited and rule-based. They do not automatically rank all source documents by authority, select a universally authoritative value, or guarantee that every contradiction has been found. A result with no remaining candidates in the implemented checks does not prove that the entire dataset is conflict-free.

Implementation:
- `src/resolution/conflict_revision_analyser.py`

Outputs include:
- `revision_events.jsonl`
- `revision_findings.jsonl`
- `conflict_analysis.jsonl`

### 3.8 Evidence Retrieval

The evidence retriever searches the structured facts using keyword matching, component information and relevance scoring. It retrieves both the original knowledge facts and the separately stored manually interpreted diagram facts.

Each retrieved record can retain its fact ID, source entity, attribute, value, source document, source location, evidence text, extraction method and relevance score.

The current implementation does not use a vector database.

Implementation:
- `src/agent/evidence_retriever.py`

### 3.9 Question Answering

The QA engine receives the user's question and retrieves potentially relevant evidence. It applies deterministic rules to generate answers for supported assessment questions.

When the required evidence is available, the system returns an answer with its supporting records. When it cannot establish an answer, it can report insufficient evidence rather than inventing a value.

The current implementation does not use an external LLM API. It is a dataset-focused, deterministic question-answering system rather than a general-purpose conversational AI model. Questions outside the implemented rules may return evidence without a fully generated answer.

Implementation:
- `src/agent/qa_engine.py`

### 3.10 User Interface

The Streamlit interface allows users to submit technical questions and view:

- Generated answers
- Answer status
- Supporting fact identifiers
- Source documents
- Source locations
- Extraction methods
- Original evidence text

Implementation:
- `ui/app.py`

## 4. Data Storage

The system uses JSON and JSONL files to store extraction results, knowledge records and analysis outputs.

JSONL was selected because it is lightweight, human-readable and easy to process one record at a time. It avoids the setup and maintenance of a database server and is suitable for the relatively small, file-based assessment dataset. JSON is used for summary and evaluation outputs that are naturally represented as a single structured object.

This choice keeps the prototype simple, but it does not provide database features such as concurrent transactions, relational constraints or advanced indexed queries. A database could be considered if the size or usage requirements increase.

Important files include:

| File | Purpose |
|---|---|
| `unified_extraction.jsonl` | Combined extraction records |
| `knowledge_facts.jsonl` | Original structured IKR records |
| `diagram_facts.jsonl` | Manually interpreted diagram relationships |
| `entity_resolution.jsonl` | Resolved component mentions |
| `revision_events.jsonl` | Identified revision events |
| `revision_findings.jsonl` | Revision-related findings |
| `conflict_analysis.jsonl` | Conflict-analysis results |
| `initial_evaluation.json` | Assessment evaluation results |

## 5. Source Reliability and Provenance

The dataset contains sources with different roles and levels of reliability, including official manuals, engineering change notices, reference files, informal field notes and material that is largely unrelated to the assessment questions.

The system preserves provenance such as the source filename, source location, source type and extraction method. Low-trust material is also identified where recognized during processing; the initial IKR build flagged eight low-trust facts from the supplied material.

These markers help reviewers understand where a record came from. They do not mean that the system automatically ranks all sources, resolves authority disputes or selects the correct value whenever documents disagree. Source reliability and applicability must still be considered when reviewing evidence and answers.

## 6. Question Answering Workflow

The current question-answering workflow consists of the following steps:

1. The user enters a technical question through the Streamlit interface.
2. The QA engine sends the question to the evidence retriever.
3. The retriever searches the structured knowledge records.
4. Potentially relevant evidence is returned with source information.
5. The QA engine checks the available evidence and applies the implemented deterministic rules.
6. An answer is generated when the required evidence is available.
7. Supporting evidence is displayed in the interface.
8. Insufficient evidence is reported when the system cannot establish an answer.

## 7. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Backend implementation |
| Streamlit | User interface |
| PyMuPDF | PDF extraction |
| openpyxl | Excel extraction |
| python-docx | DOCX extraction |
| python-pptx | PPTX extraction |
| BeautifulSoup4 | HTML extraction |
| Pillow | Image processing |
| pytesseract | OCR integration |
| Tesseract OCR | OCR engine |
| JSON / JSONL | Knowledge storage |

## 8. Evaluation, Information Loss and Confidence

### 8.1 Evaluation Results

The system was evaluated using the 23 questions supplied with the assessment dataset. The latest recorded evaluation produced:

- 18 questions with status `answered`.
- 5 questions with status `insufficient_evidence`.
- 23 questions processed in total.

The `answered` status indicates that the implemented QA rules generated a response using retrieved evidence. It is not a count of independently verified correct answers. Separate answer-correctness and evidence-quality metrics have not been measured, so no accuracy percentage or evidence-coverage score is claimed.

An insufficient-evidence result may mean that the requested information is absent from the supplied material, was not captured during extraction, or was not retrieved by the current keyword-based retrieval process.

The evaluation output is stored at `data/processed/initial_evaluation.json`.

### 8.2 Information Loss and Extraction Limitations

Information can be lost or simplified during extraction. Text extractors may not preserve all table structure, merged-cell relationships, page layout or the spatial relationships represented by lines and shapes in diagrams. OCR may misread characters, omit unclear text or separate information that originally appeared together. These issues are relevant to scanned calibration material, screenshots, component identifiers and diagram labels.

Some IKR records therefore contain text fragments or individual statements rather than a complete interpretation of the source. The 13 diagram relationships were added through manual interpretation because text extraction alone did not provide the required topology. The system does not claim automatic diagram understanding.

No numerical extraction-loss percentage has been measured. The limitations are described qualitatively based on the extraction process and observed OCR and layout issues.

### 8.3 Confidence and Uncertainty

The system retains source provenance and extraction-method labels, and it distinguishes answered results from insufficient-evidence results. Some records are marked as low-trust during processing, but these indicators are not a calibrated probability that a fact or answer is correct.

The current implementation does not calculate an end-to-end numerical confidence score. Uncertainty is communicated through evidence availability, answer status, source details and explicit insufficient-evidence responses. Users should review the original source when the extracted text is incomplete, noisy, ambiguous or manually interpreted.

## 9. Conclusion

The AEGIS Knowledge System provides a modular approach to extracting and organizing technical engineering information and answering questions with traceable supporting evidence.

The architecture combines multi-format document extraction, selective OCR, Intermediate Knowledge Representation, entity resolution, revision analysis, evidence retrieval and deterministic question answering.

The system preserves source information, distinguishes manually interpreted diagram relationships from automatically extracted text, and reports when the available evidence is insufficient. Its current limitations include OCR and layout-related information loss, incomplete semantic interpretation of some extracted records, limited conflict checks and deterministic question-answering rules.

The current implementation provides a working foundation for evidence-grounded technical document analysis using the supplied AEGIS assessment dataset.
