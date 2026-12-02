// ========================================
// Data loading and chart initialization
// ========================================

// Store the datasets so we can redraw charts
// without fetching the CSV files again.
let raceData = [];
let metricsData = [];
let dataReady = false;


// ========================================
// Load and prepare data
// ========================================

async function loadData() {

    try {

        // Load both CSV files simultaneously.
        const [races, metrics] = await Promise.all([
            d3.csv("data/race_comparison.csv", d3.autoType),
            d3.csv("data/metrics.csv", d3.autoType)
        ]);

        // Store the loaded datasets.
        raceData = races;
        metricsData = metrics;

        // Validate the required fields.
        validateData();

        // Inspect the datasets in the browser console.
        console.log("Race data:", raceData);
        console.log("Evaluation metrics:", metricsData);

        // Wait for fonts before measuring chart dimensions.
        if (document.fonts) {
            await document.fonts.ready;
        }

        dataReady = true;

        // Render all four standard visualizations.
        renderCharts();

        // Initialize scroll-driven visualizations.
        initializeScrolly(raceData, metricsData);

        // Initialize prediction market interactives.
        initializeMarkets(raceData);

        // Recalculate scroll positions after adding new content.
        resizeScrolly();

        console.log("All visualizations initialized.");

    } catch (error) {

        dataReady = false;

        console.error("Error loading or rendering data:", error);

        // Display a readable error instead of empty charts.
        document.querySelectorAll(
            ".chart, #opening-graphic, #race-story-graphic"
        ).forEach(chart => {
            chart.textContent =
                "Unable to load visualization. Please refresh the page.";
        });

    }
}


// ========================================
// Data validation
// ========================================

function validateData() {

    if (raceData.length === 0) {
        throw new Error("Race comparison dataset is empty.");
    }

    if (metricsData.length === 0) {
        throw new Error("Evaluation metrics dataset is empty.");
    }

    const requiredFields = [
        "state",
        "model_A_probability",
        "fundamentals_probability",
        "market_probability",
        "actual_outcome",
        "brier_improvement"
    ];

    // Confirm that all required columns exist.
    requiredFields.forEach(field => {

        if (!raceData.columns.includes(field)) {
            throw new Error(`Missing race data column: ${field}`);
        }

    });

    const probabilityFields = [
        "model_A_probability",
        "fundamentals_probability",
        "market_probability"
    ];

    // Confirm that probabilities are valid numbers.
    raceData.forEach(row => {

        probabilityFields.forEach(field => {

            const value = row[field];

            if (
                !Number.isFinite(value) ||
                value < 0 ||
                value > 1
            ) {
                throw new Error(
                    `Invalid ${field} for ${row.state}`
                );
            }

        });

        // Outcomes must be binary.
        if (![0, 1].includes(row.actual_outcome)) {
            throw new Error(
                `Invalid election outcome for ${row.state}`
            );
        }

        if (!Number.isFinite(row.brier_improvement)) {
            throw new Error(
                `Invalid Brier error difference for ${row.state}`
            );
        }

    });

    // Confirm that all three evaluation metrics are available.
    const expectedModels = [
        "Model A",
        "Model B",
        "Polymarket"
    ];

    expectedModels.forEach(model => {

        const result = metricsData.find(
            row =>
                row.subset === "all_races" &&
                row.model === model
        );

        if (
            !result ||
            !Number.isFinite(result.brier_score) ||
            result.brier_score < 0 ||
            result.brier_score > 1
        ) {
            throw new Error(
                `Missing or invalid Brier score for ${model}`
            );
        }

    });

    // Check the expected evaluation cohort size.
    if (raceData.length !== 27) {
        throw new Error(
            `Expected 27 races, found ${raceData.length}.`
        );
    }

    // Confirm that each state appears only once.
    const uniqueStates = new Set(
        raceData.map(row => row.state)
    );

    if (uniqueStates.size !== raceData.length) {
        throw new Error("Duplicate states in race comparison data.");
    }

    console.log("Data validation passed.");

}


// ========================================
// Render standard visualizations
// ========================================

function renderCharts() {

    // Prevent rendering before data is available.
    if (!dataReady) {
        return;
    }

    // Hide any open tooltip before redrawing.
    hideTooltip();

    // Chart 1: Expected Democratic victories.
    drawExpectedWins(raceData);

    // Chart 2: Forecasting performance.
    drawBrierComparison(metricsData);

    // Chart 3: State-level probability comparison.
    drawStateComparison(raceData);

    // Chart 4: Race-level Brier error differences.
    drawErrorContributions(raceData);

}


// ========================================
// Responsive chart rendering
// ========================================

let resizeTimer;
let previousWidth = window.innerWidth;

window.addEventListener("resize", () => {

    // Ignore height-only changes, such as mobile browser scrolling.
    if (window.innerWidth === previousWidth) {
        return;
    }

    const crossedBreakpoint =
        (previousWidth <= 800) !== (window.innerWidth <= 800);

    previousWidth = window.innerWidth;

    // Wait until the user finishes resizing.
    clearTimeout(resizeTimer);

    resizeTimer = setTimeout(() => {

        if (!dataReady) {
            return;
        }

        // Redraw the standard charts.
        renderCharts();

        // Reinitialize Scrollama if switching between
        // desktop and mobile layouts.
        if (crossedBreakpoint) {

            initializeScrolly(raceData, metricsData);

        } else {

            // Recalculate scroll-trigger positions.
            resizeScrolly();

        }

    }, 150);

});


// ========================================
// Global interactions
// ========================================

// Dismiss tooltips when clicking outside a chart row.
document.addEventListener("click", event => {

    if (!event.target.closest(".state-row")) {
        hideTooltip();
    }

    // Close information popovers when clicking outside them.
    document.querySelectorAll(".legend-info[open]")
        .forEach(details => {

            if (!details.contains(event.target)) {
                details.open = false;
            }

        });

});


// Allow users to dismiss tooltips with Escape.
document.addEventListener("keydown", event => {

    if (event.key === "Escape") {

        hideTooltip();

        document.querySelectorAll(".legend-info[open]")
            .forEach(details => {
                details.open = false;
            });

    }

});


// ========================================
// Initialize the website
// ========================================

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", loadData);
} else {
    loadData();
}