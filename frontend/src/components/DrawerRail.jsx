export default function DrawerRail({ steps, activeStep, completedSteps, onSelect }) {
  return (
    <nav className="drawer-rail" aria-label="Review setup steps">
      {steps.map((step, i) => {
        const isActive = step.id === activeStep;
        const isComplete = completedSteps.includes(step.id);
        const isReachable = i === 0 || completedSteps.includes(steps[i - 1].id);
        return (
          <button
            key={step.id}
            type="button"
            className={`drawer-tab${isActive ? " is-active" : ""}${isComplete ? " is-complete" : ""}`}
            onClick={() => isReachable && onSelect(step.id)}
            disabled={!isReachable}
            aria-current={isActive ? "step" : undefined}
          >
            <span className="tab-index">{String(i + 1).padStart(2, "0")}</span>
            <span className="tab-label">{step.label}</span>
          </button>
        );
      })}
    </nav>
  );
}
