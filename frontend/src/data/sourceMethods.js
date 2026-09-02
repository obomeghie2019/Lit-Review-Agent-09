export const SOURCE_METHODS = [
  {
    id: "pdf",
    code: "PDF",
    name: "Upload PDFs",
    description: "Drop local PDF files directly. Best when you already have the papers saved.",
  },
  {
    id: "doi",
    code: "DOI",
    name: "Enter DOIs",
    description: "Paste DOIs and the agent resolves each to an open-access PDF where one exists.",
  },
  {
    id: "url",
    code: "URL",
    name: "Enter URLs",
    description: "Paste direct links to PDF files hosted online.",
  },
  {
    id: "database",
    code: "DB",
    name: "Search a Database",
    description: "Search PubMed or arXiv by keyword and pick results to include.",
  },
];

export const DATABASES = [
  { id: "pubmed", name: "PubMed" },
  { id: "arxiv", name: "arXiv" },
];
