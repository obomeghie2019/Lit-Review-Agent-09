import { useEffect, useState } from "react";
import "./App.css";
import DrawerRail from "./components/DrawerRail";
import ReviewTypeDrawer from "./components/ReviewTypeDrawer";
import SourceMethodDrawer from "./components/SourceMethodDrawer";
import SourceInputDrawer from "./components/SourceInputDrawer";
import ConfirmDrawer from "./components/ConfirmDrawer";
import ReviewProgress from "./components/ReviewProgress";
import { startReview, uploadPdfs, getReviewStatus, downloadReport } from "./api/client";

const STEPS = [
  { id: "review-type", label: "Review Type" },
  { id: "source-method", label: "Source Method" },
  { id: "provide-sources", label: "Provide Sources" },
  { id: "confirm", label: "Confirm" },
];

export default function App() {
  const [activeStep, setActiveStep] = useState("review-type");
  const [completedSteps, setCompletedSteps] = useState([]);

  const [reviewType, setReviewType] = useState(null);
  const [sourceMethod, setSourceMethod] = useState(null);
  const [sources, setSources] = useState({ files: [], text: "", selectedIds: [] });

  const [submitStatus, setSubmitStatus] = useState("idle"); // idle | loading | error | done
  const [submitError, setSubmitError] = useState("");
  const [jobId, setJobId] = useState(null);
  const [jobStatus, setJobStatus] = useState(null);
  const [downloading, setDownloading] = useState(false);

  const advance = (from, to) => {
    setCompletedSteps((prev) => (prev.includes(from) ? prev : [...prev, from]));
    setActiveStep(to);
  };

  // Poll job status every 2s while a review is running.
  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;

    const poll = async () => {
      try {
        const status = await getReviewStatus(jobId);
        if (cancelled) return;
        setJobStatus(status);
        if (status.status === "running") {
          timer = setTimeout(poll, 2000);
        }
      } catch {
        if (!cancelled) setJobStatus({ status: "failed", error: "Lost connection to the review backend." });
      }
    };

    let timer = setTimeout(poll, 800);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [jobId]);

  const handleDownload = async () => {
    setDownloading(true);
    try {
      const blob = await downloadReport(jobId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "Literature_Review.docx";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      setJobStatus((prev) => ({ ...prev, error: "Download failed. The file may not be ready yet." }));
    } finally {
      setDownloading(false);
    }
  };

  const handleSubmit = async () => {
    setSubmitStatus("loading");
    setSubmitError("");
    try {
      let sourceList = [];
      if (sourceMethod === "pdf") {
        const uploaded = await uploadPdfs(sources.files);
        sourceList = uploaded.paths || [];
      } else if (sourceMethod === "doi" || sourceMethod === "url") {
        sourceList = sources.text.split("\n").map((l) => l.trim()).filter(Boolean);
      } else if (sourceMethod === "database") {
        sourceList = sources.selectedIds;
      }

      const res = await startReview({ reviewType, sourceMethod, sources: sourceList });
      setJobId(res.jobId);
      setJobStatus({ status: "running", stage: "queued" });
      setSubmitStatus("done");
    } catch (err) {
      setSubmitStatus("error");
      setSubmitError(
        "Couldn't reach the review backend yet. This screen posts to /api/reviews — connect it to the FastAPI service (see README) to run a live review."
      );
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <span className="eyebrow">Literature Review Agent — Accession Desk</span>
        <h1>Set up a new review</h1>
        <p>
          Every paper is read in full before it's summarized. Sources that can't be accessed are
          logged, not guessed at.
        </p>
      </header>

      <DrawerRail
        steps={STEPS}
        activeStep={activeStep}
        completedSteps={completedSteps}
        onSelect={setActiveStep}
      />

      <div className="drawer-body">
        {activeStep === "review-type" && (
          <ReviewTypeDrawer
            value={reviewType}
            onChange={setReviewType}
            onNext={() => advance("review-type", "source-method")}
          />
        )}

        {activeStep === "source-method" && (
          <SourceMethodDrawer
            value={sourceMethod}
            onChange={setSourceMethod}
            onNext={() => advance("source-method", "provide-sources")}
            onBack={() => setActiveStep("review-type")}
          />
        )}

        {activeStep === "provide-sources" && (
          <SourceInputDrawer
            sourceMethod={sourceMethod}
            sources={sources}
            onChange={setSources}
            onNext={() => advance("provide-sources", "confirm")}
            onBack={() => setActiveStep("source-method")}
          />
        )}

        {activeStep === "confirm" && (
          <ConfirmDrawer
            reviewType={reviewType}
            sourceMethod={sourceMethod}
            sources={sources}
            onBack={() => setActiveStep("provide-sources")}
            onSubmit={handleSubmit}
            submitStatus={submitStatus}
            submitError={submitError}
            jobStarted={Boolean(jobId)}
          >
            {jobId && (
              <ReviewProgress jobStatus={jobStatus} onDownload={handleDownload} downloading={downloading} />
            )}
          </ConfirmDrawer>
        )}
      </div>
    </div>
  );
}
