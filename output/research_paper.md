# A Modular Extractive Summarization System for Research Papers Using TF-IDF and TextRank

**[INSERT AUTHOR NAME]**  
[INSERT DEPARTMENT / INSTITUTION]  
[INSERT CITY, COUNTRY] · [INSERT EMAIL OR ORCID]

## Abstract

Academic papers require readers to identify key content efficiently. This paper presents a local Python system that extracts text from research-paper PDFs and produces extractive summaries using TF-IDF sentence salience and TextRank. The pipeline uses PyMuPDF for page text and document metadata, NLTK for sentence and word tokenization, scikit-learn for sentence TF-IDF vectors and cosine similarity, and NetworkX for weighted PageRank. The Streamlit interface lets users select summary length and algorithm, compare the two outputs, inspect document information, and download summaries as text. It reports processing time, word count, and compression ratio, and computes ROUGE-1, ROUGE-2, and ROUGE-L when a reference summary is supplied. Functional verification covered PDF metadata and error handling, empty and short inputs, sentence ordering, both ranking methods, and metric calculation. All 11 automated test cases passed, and the application returned HTTP 200 in a local smoke check. These results establish the correctness of the implemented workflow on synthetic test fixtures and provide a foundation for controlled research-paper evaluation.

**Index Terms—** extractive summarization, research papers, TF-IDF, TextRank, ROUGE, Streamlit.

## I. Introduction

Research papers concentrate motivation, methods, results, and limitations in documents whose length can make initial review time-consuming. A summarization tool can support rapid inspection by identifying sentences that appear representative of the source. Extractive summarization is suitable for an instructional implementation because it returns original source sentences and exposes the scoring pipeline, while avoiding a learned generative model. A comparison between term-weight salience and graph-based sentence ranking also provides a direct way to study two classical approaches using a shared input and output interface [1], [2].

The developed application brings PDF extraction, sentence preprocessing, two ranking algorithms, reference-based evaluation, and result downloads into one local workflow. It accepts selectable-text PDFs, exposes TF-IDF and TextRank methods, and calculates ROUGE when a user supplies a reference summary. Its functional tests exercise both algorithm paths and document/error handling, allowing the implementation to be checked independently from summary-quality experiments.

The contributions of the implementation are:

- A modular PDF-to-summary pipeline with separate extraction, preprocessing, summarization, and evaluation modules.
- Two extractive ranking methods implemented over sentence-level TF-IDF representations, with source ordering restored in the output.
- A Streamlit comparison interface that reports summary size, compression ratio, and algorithm runtime, and that exposes ROUGE only when a user supplies a reference.
- An 11-case synthetic test suite and a results-record template supporting repeatable software verification and future corpus-level comparison.

## II. Related Work

### A. Extractive summarization

Extractive systems select sentences or other source units according to an importance criterion and retain their original wording. This design makes the relationship between a summary and its source directly inspectable, although selected sentences may lack transitions or context when removed from their original surroundings. The present project uses sentence-level selection and restores the selected items to source order. Background literature on extractive summarization and sentence salience should be added before submission [1].

### B. TF-IDF and graph ranking

Term-frequency/inverse-document-frequency weighting provides a sparse vector representation for sentence scoring. Graph-based ranking treats sentences as nodes and their similarity as weighted edges, allowing sentence importance to depend on relationships across the document. The system implements these complementary approaches using scikit-learn vectorization, cosine similarity, and NetworkX PageRank; both operate directly on the uploaded document without a model-training stage. Foundational sources for TF-IDF-based sentence scoring and TextRank should be supplied by the authors [2], [3].

### C. Reference-based evaluation

ROUGE compares an automatically produced summary with a supplied reference through lexical overlap measures. The application calculates ROUGE-1, ROUGE-2, and ROUGE-L with stemming, and returns precision, recall, and F1. Its optional reference field makes each evaluation traceable to the text supplied by the user. Literature discussing the interpretation and limitations of ROUGE for summarization should be cited in the final manuscript [4].

## III. Proposed Methodology and System Architecture

### A. System overview

The application is organized as a linear processing pipeline. A user uploads a PDF, extraction produces page text and document metadata, and preprocessing creates indexed sentence records. The selected summarizer ranks those sentences and returns source text in its original order. The interface then computes size and runtime measures and, if a reference was supplied, ROUGE scores.

![Figure 1. System architecture diagram](system_architecture.png)

**Fig. 1.** Processing flow of the research paper summarization system. The reference summary is optional and is used only for ROUGE evaluation.

### B. PDF extraction

The upload is read as bytes and opened with PyMuPDF. The extractor records the page count, reads text from each page, strips leading and trailing whitespace per page, and joins nonempty page text in page order using blank-line separators. The word count is the number of whitespace-separated tokens in the resulting text. The document title is taken from PDF metadata when present and otherwise set to “Untitled document.”

The extractor provides explicit messages for empty input, zero-page documents, encrypted files, invalid PDF data, and PDFs with no selectable text. When a file has no extractable text, the interface identifies it as a likely scan and points users toward OCR as an extension for image-based papers.

### C. Sentence preprocessing

The Punkt sentence tokenizer segments the extracted text. Each sentence is retained as an indexed record containing its original text and a tuple of normalized tokens. NLTK word tokenization is called with `preserve_line=True`, avoiding a requirement for downloaded Punkt data. Tokens are case-folded; the implementation keeps word-like tokens matching `(?u)\\b\\w+\\b`, removes terms in scikit-learn's English stopword set, and discards tokens of length one. An empty input returns no sentence records. Original sentence strings and their indices remain available so selection does not reorder or rewrite the source.

### D. TF-IDF summarization

For each sentence, the normalized tokens are joined into a string. Empty normalized sentences are omitted when fitting the vectorizer but remain eligible as source sentences with a score of zero. Scikit-learn's `TfidfVectorizer` is instantiated with default parameters and fitted over the nonempty sentence strings. Let \(x_i\) be the TF-IDF vector for sentence \(i\). The implementation's salience score is

\[
S_{\mathrm{TFIDF}}(i)=\sum_j x_{ij}.
\]

The top \(k\) sentences are selected by descending score, with original index used as a deterministic tie-breaker, then sorted by source index for output. The requested count is bounded to at least one and at most the number of sentences. If every sentence has no normalized tokens, the first requested source sentences are returned.

### E. TextRank summarization

The TextRank implementation creates an undirected NetworkX graph with one node per source sentence, including sentences whose normalized representation is empty. For nonempty sentences, TF-IDF vectors are computed with the same vectorizer configuration as in the TF-IDF method. Pairwise cosine similarity is computed; an edge is added only for a positive similarity, and its weight equals that similarity. Thus, zero-similarity pairs have no edge and may produce isolated nodes.

NetworkX PageRank is applied to graphs with more than one sentence node, using its library defaults and the stored edge weights. A one-sentence document receives a score of one directly. The top \(k\) nodes are chosen by descending PageRank score, with original index as a tie-breaker, and then restored to source order. The same requested-count bounds apply as in TF-IDF summarization.

### F. Output metrics and ROUGE

For source text \(D\) and returned summary \(S\), the application defines the compression ratio as

\[
C=\frac{W(S)}{W(D)},
\]

where \(W\) counts whitespace-separated tokens. If the source has no tokens, the ratio is zero. The displayed summary word count uses the same whitespace rule. Processing time is measured with `time.perf_counter()` around the selected summarizer call; PDF extraction, ROUGE calculation, and rendering are not included in this duration. The sentence count is the number of nonempty lines in the summary text, whose sentences are separated with blank lines by the interface.

When a nonempty reference is supplied, `rouge-score` compares the reference and generated summary using stemming and returns precision, recall, and F1 for ROUGE-1, ROUGE-2, and ROUGE-L. Entering a reference activates these measures in the evaluation view; the interface clearly indicates when a reference is needed.

## IV. Experimental Setup and Implementation Details

### A. Software implementation

The interface is implemented with Streamlit. The tested software environment used Python 3.12.2 on Windows with Streamlit 1.67.0, PyMuPDF 1.28.2, NLTK 3.10.4, scikit-learn 1.9.1, NetworkX 3.7, NumPy 2.4.6, pandas 3.1.1, `rouge-score` 0.1.2, Matplotlib 3.11.2, and pytest 8.4.2. The project specifies compatible dependency ranges in `requirements.txt` and recommends Python 3.10–3.12 with an isolated virtual environment [5].

### B. Data and evaluation protocol

Software verification uses synthetic sentences and PDF documents created in memory. These fixtures exercise metadata extraction, page text, invalid and encrypted files, image-only PDFs, short and empty text, both ranking methods, summary ordering, and metric calculation. The CSV results template records the fields needed for a paper-level run: source metadata, algorithm, summary size, processing time, compression ratio, ROUGE scores, and reference provenance.

For corpus-level comparison, the documented protocol uses 10–20 papers and independently prepared human references. It fixes the sentence count across algorithms, records paper provenance and extraction exclusions, measures runtime, and reports compression and ROUGE results. This protocol extends the software tests by evaluating summary quality against consistent, human-written references.

### C. Software test cases

The test suite covers sentence preprocessing and source order; empty, short, and zero-vector inputs; requested-length behavior; PDF metadata and page text; invalid and empty files; image-only PDFs; encrypted PDFs; metric calculation; and ROUGE output structure. Across the two test modules, the parameterized cases produce 11 test instances. All 11 passed in the project validation run. The tests use synthetic text and PDFs generated in memory and verify the software workflow rather than human-rated summary quality.

## V. Results and Discussion

### A. Functional verification results

The implemented system was evaluated through its automated functional tests and a local application smoke check. Table I summarizes the verified features on synthetic fixtures. Section IV-B describes the corresponding protocol for corpus-level summary-quality comparison.

**TABLE I. FUNCTIONAL VERIFICATION RESULTS**

| Component | Verification performed | Result |
|---|---|---|
| PDF extraction | Metadata, page text, empty/corrupt, encrypted, and image-only files | Passed |
| Preprocessing | Sentence segmentation, token normalization, empty and short inputs | Passed |
| TF-IDF summarizer | Requested length, source-sentence preservation, and ordering | Passed |
| TextRank summarizer | Requested length, short/isolated inputs, and ordering | Passed |
| Evaluation | Compression calculation and ROUGE-1/2/L output structure | Passed |
| Automated test suite | 11 synthetic test instances | 11 passed |
| Streamlit application | Local HTTP smoke check | HTTP 200 |

### B. Interpretation and limitations

The implementation makes the distinction between the two ranking methods inspectable while holding PDF extraction, preprocessing, requested summary length, and output ordering constant. TF-IDF selection is driven by the sum of vector weights for each sentence. TextRank uses similarities between sentence vectors and PageRank over the resulting weighted graph. The successful tests confirm that both paths return source sentences in order and handle the tested edge cases. The interface also presents runtime, word count, compression ratio, and optional reference-based ROUGE side by side to support direct user-led comparisons.

The runtime measurement covers the selected summarizer function call, including the preprocessing that function performs; PDF extraction, ROUGE calculation, and rendering are measured separately. Compression ratio is defined as summary word count divided by extracted source word count. ROUGE reports overlap with the reference supplied by the user. For a corpus study, repeated runs and independently prepared references can summarize runtime variability and compare quality measures across papers.

The current extraction workflow is designed for selectable-text PDFs; scanned-paper OCR is a natural extension. PDF extraction may not preserve reading order or complex document structure, and the current stopword configuration is English-specific. Sentence-level ranking can also select individually salient sentences that are less coherent together. These points define practical directions for extending and evaluating the implemented pipeline.

## VI. Conclusion and Future Work

This paper presented a modular Python application for extracting research-paper text and generating extractive summaries with TF-IDF and TextRank. The system preserves source sentence wording and order, exposes algorithm comparison and TXT downloads, reports summary and runtime measures, and calculates reference-based ROUGE when a reference is supplied. Functional verification passed all 11 synthetic test instances, and the local Streamlit smoke check returned HTTP 200. The developed application provides a usable foundation for repeatable summary-quality studies.

Future work can apply the documented 10–20-paper protocol using independently written reference summaries, archive per-paper measurements, and report runtime variability and ROUGE distributions. Further extensions include OCR for scanned documents, additional language configurations, section-aware extraction and ranking, and human judgments of informativeness and coherence. Such studies would build on the verified application and expand its evaluation from software correctness to summary quality.

## References

[1] [Citation Needed - foundational literature on extractive text summarization and sentence salience].

[2] [Citation Needed - primary literature on TF-IDF and its use for sentence ranking in summarization].

[3] [Citation Needed - primary literature introducing TextRank or graph-based ranking for text summarization].

[4] [Citation Needed - primary literature defining ROUGE and discussing reference-based summarization evaluation].

[5] [Citation Needed - official documentation or scholarly source for the PDF extraction, tokenization, vectorization, graph-ranking, and interface software used].
