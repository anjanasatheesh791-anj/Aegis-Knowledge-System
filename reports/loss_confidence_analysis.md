# Loss and Confidence Analysis

## 1. Overview

This report analyses potential information loss and uncertainty in the Aegis Knowledge System. It considers document extraction, OCR, knowledge representation, entity resolution, evidence retrieval, and question answering.

The system uses deterministic extraction rules and evidence-based retrieval. It does not currently calculate calibrated confidence scores or probabilistic answer confidence.

## 2. Evaluation Summary

The initial evaluation contains 23 questions.

| Metric | Result |
|---|---:|
| Total questions | 23 |
| Answered | 18 |
| Insufficient evidence | 5 |
| Answer coverage | 78.3% |
| Total evidence records | 63 |
| Average evidence records per answered question | 3.5 |
| Answered questions with evidence | 18/18 |
| Unanswered questions with zero evidence | 5/5 |

Answer coverage is not answer accuracy. The evaluation does not yet use an independently verified answer key to calculate accuracy, precision, or recall.

## 3. Potential Sources of Information Loss

### 3.1 Document Extraction

Different file formats require different extraction methods. Tables, diagrams, formatting, and relationships between document elements may not always be preserved as ordinary text.

The system extracts structured information from PDF, DOCX, HTML, PPTX, XLSX, JSON, and image files. However, extracted text may not preserve every visual or structural relationship in the original document.

### 3.2 OCR Uncertainty

OCR is used when ordinary text extraction is insufficient, particularly for scanned documents and screenshots.

OCR can introduce character recognition errors, especially with small text, poor image quality, unusual symbols, and technical identifiers.

For example, a sensor identifier containing punctuation may require normalization before it can be matched with a component register entry.

The evaluation evidence contains 2 OCR-derived records. This is a count of evidence records, not a measurement of OCR accuracy.

### 3.3 Diagram Interpretation

The hydraulic schematic contributed 2 manually interpreted evidence records.

These records represent relationships interpreted from diagram connection lines. Manual interpretation may introduce uncertainty because a visual connection can require engineering context.

The system identifies these records as manually interpreted rather than presenting them as automatically extracted facts.

### 3.4 Entity Resolution

Entity resolution normalizes known aliases and component references.

For example, punctuation and formatting variations in sensor identifiers can be normalized to match a known component.

Incorrect alias definitions could merge unrelated components. To reduce this risk, the system avoids automatically merging unknown or ambiguous references.

### 3.5 Evidence Retrieval

The evidence retriever uses keyword matching, alias information, and question-specific prioritization.

This approach is lightweight and explainable, but it may fail when a question uses terminology that differs significantly from the source documents.

A retrieved evidence record may also be relevant without fully answering the question. Therefore, evidence retrieval alone does not guarantee answer correctness.

### 3.6 Question Answering

The QA engine generates answers using retrieved evidence and returns an insufficient-evidence status when supporting information is unavailable for the evaluated questions.

The five unanswered evaluation questions concern information not found in the available knowledge base:

- Maximum continuous operating temperature of PS-04A.
- Calibration interval of the voltage sensor.
- Approver of ECN-1058.
- Mean time between failures of IV-21.
- Compatibility with a three-phase 400V supply.

This demonstrates the importance of distinguishing missing information from verified information.

## 4. Confidence Analysis

The current system does not generate calibrated numerical confidence scores for extracted facts or final answers.

Confidence is therefore assessed qualitatively:

| Area | Main uncertainty |
|---|---|
| Rule-based extraction | Accuracy of extraction rules and source formatting |
| OCR extraction | Character recognition errors |
| Manual diagram interpretation | Human interpretation of visual connections |
| Entity resolution | Incorrect or ambiguous alias matching |
| Evidence retrieval | Missing or incorrectly prioritized evidence |
| Question answering | Incomplete evidence or incorrect interpretation |

The current IKR schema does not provide a validated numerical confidence measurement. Missing confidence values must not be interpreted as zero confidence or as guaranteed correctness.

## 5. Evidence Distribution

The 63 evidence records used in the evaluation were classified as follows:

| Extraction method | Records |
|---|---:|
| Rule-based | 59 |
| Manual | 2 |
| OCR | 2 |
| Total | 63 |

The evidence came from 11 source documents.

These figures describe the evidence records used in this evaluation, not the complete distribution of extraction methods across every source fact.

## 6. Risk Reduction Measures

The implementation uses the following measures to reduce information loss and unsupported answers:

- Retains source filenames and source locations for traceability.
- Preserves evidence text and extraction method.
- Uses selective OCR rather than applying OCR unnecessarily.
- Keeps manually interpreted diagram facts identifiable.
- Uses known aliases for entity resolution and avoids merging ambiguous references.
- Preserves original extracted facts during entity and revision analysis.
- Distinguishes known revision changes from possible conflicts.
- Returns insufficient evidence for the five unsupported evaluation questions.
- Displays supporting evidence in the question-answering interface.

## 7. Current Limitations

The following capabilities are not yet implemented or validated:

- Calibrated confidence scores.
- Automated OCR accuracy measurement.
- Semantic retrieval using an embedding model.
- Independent human-verified answer labels for all evaluation questions.
- Quantitative answer accuracy, precision, and recall.
- Automated source-authority ranking.
- Automatic validation of manually interpreted diagram relationships.

## 8. Conclusion

The initial evaluation demonstrates that the system can answer 18 of 23 questions with supporting evidence and identify five questions for which sufficient evidence is unavailable.

The main sources of uncertainty are document structure, OCR recognition, manual diagram interpretation, entity resolution, and heuristic evidence retrieval.

The system prioritizes traceability and evidence-grounded answers over unsupported predictions. Further evaluation against a manually verified answer key and the addition of validated confidence measurements would be required before making claims about answer accuracy or reliability.
