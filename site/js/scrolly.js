
// ========================================
// Scrollytelling configuration
// ========================================

const reducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
);

const STORY_COLORS = {
    neutral: "#d9d7d2",
    model: "#527fa8",
    market: "#287d70",
    democrat: "#527fa8",
    republican: "#b66b60",
    text: "#252525",
    muted: "#686868"
};

let storyScrollers = [];


// Return zero-duration transitions for users
// who prefer reduced motion.
function storyDuration(duration = 650) {
    return reducedMotion.matches ? 0 : duration;
}


// ========================================
// Calculate story statistics from the data
// ========================================

function getStoryStats(races, metrics) {

    const modelMetric = metrics.find(
        d => d.subset === "all_races" &&
             d.model === "Model B"
    );

    const marketMetric = metrics.find(
        d => d.subset === "all_races" &&
             d.model === "Polymarket"
    );

    return {
        total: races.length,

        baselineWins: d3.sum(
            races,
            d => d.model_A_probability
        ),

        modelWins: d3.sum(
            races,
            d => d.fundamentals_probability
        ),

        marketWins: d3.sum(
            races,
            d => d.market_probability
        ),

        actualWins: d3.sum(
            races,
            d => d.actual_outcome
        ),

        brierReduction:
            1 - (
                marketMetric.brier_score /
                modelMetric.brier_score
            )
    };
}


// ========================================
// Populate inline statistics in the article
// ========================================

function populateStoryText(races, stats) {

    const values = {
        "model-wins": stats.modelWins.toFixed(1),
        "market-wins": stats.marketWins.toFixed(1),
        "actual-wins": stats.actualWins,
        "brier-reduction": d3.format(".0%")(
            stats.brierReduction
        )
    };

    Object.entries(values).forEach(([key, value]) => {

        d3.selectAll(`[data-stat="${key}"]`)
            .text(value);

    });

    // Insert state-specific probabilities.
    d3.selectAll("[data-race]").each(function() {

        const element = d3.select(this);

        const state = element.attr("data-race");
        const field = element.attr("data-field");

        const race = races.find(d => d.state === state);

        if (race && Number.isFinite(race[field])) {

            element.text(
                d3.format(".1%")(race[field])
            );

        } else {

            element.text("unavailable");

        }

    });
}


// ========================================
// Opening graphic
// ========================================

function createOpeningStory(stats) {

    const container = d3.select("#opening-graphic");

    container.selectAll("*").remove();

    const width = 600;
    const height = 480;

    const svg = container.append("svg")
        .attr("viewBox", `0 0 ${width} ${height}`)
        .attr("role", "img")
        .attr(
            "aria-label",
            "Expected and observed Democratic Senate victories"
        );

    const defs = svg.append("defs");

    const columns = 9;
    const spacing = 54;
    const radius = 19;

    const gridWidth = (columns - 1) * spacing;
    const startX = (width - gridWidth) / 2;
    const startY = 235;

    // One circle for each race.
    const seats = d3.range(stats.total).map(i => ({
        index: i,
        x: startX + (i % columns) * spacing,
        y: startY + Math.floor(i / columns) * spacing
    }));

    // Create a gradient for every circle.
    // This allows fractional expected victories.
    const gradients = defs.selectAll("linearGradient")
        .data(seats)
        .join("linearGradient")
        .attr("id", d => `seat-gradient-${d.index}`)
        .attr("x1", "0%")
        .attr("x2", "100%")
        .attr("y1", "0%")
        .attr("y2", "0%");

    gradients.each(function() {

        const gradient = d3.select(this);

        gradient.append("stop")
            .attr("class", "filled-start")
            .attr("offset", "0%");

        gradient.append("stop")
            .attr("class", "filled-end")
            .attr("offset", "0%");

        gradient.append("stop")
            .attr("class", "empty-start")
            .attr("offset", "0%");

        gradient.append("stop")
            .attr("class", "empty-end")
            .attr("offset", "100%");

    });

    // Large animated statistic.
    const number = svg.append("text")
        .attr("class", "story-number")
        .attr("x", width / 2)
        .attr("y", 110)
        .attr("text-anchor", "middle")
        .attr("fill", STORY_COLORS.text)
        .text(stats.total);

    let displayedValue = stats.total;

    const label = svg.append("text")
        .attr("class", "story-label")
        .attr("x", width / 2)
        .attr("y", 150)
        .attr("text-anchor", "middle")
        .text("Senate races");

    const dots = svg.selectAll(".seat-dot")
        .data(seats)
        .join("circle")
        .attr("class", "seat-dot")
        .attr("cx", d => d.x)
        .attr("cy", d => d.y)
        .attr("r", radius)
        .attr(
            "fill",
            d => `url(#seat-gradient-${d.index})`
        );

    const caption = svg.append("text")
        .attr("class", "story-caption")
        .attr("x", width / 2)
        .attr("y", 405)
        .attr("text-anchor", "middle");

    const steps = [
        {
            value: stats.total,
            label: "Senate races",
            color: STORY_COLORS.neutral,
            emptyColor: STORY_COLORS.neutral,
            numberColor: STORY_COLORS.text,
            caption: "Each circle represents one race.",
            integer: true
        },
        {
            value: stats.modelWins,
            label: "Expected Democratic victories",
            color: STORY_COLORS.model,
            emptyColor: STORY_COLORS.neutral,
            numberColor: STORY_COLORS.model,
            caption: "Political and economic model",
            integer: false
        },
        {
            value: stats.marketWins,
            label: "Expected Democratic victories",
            color: STORY_COLORS.market,
            emptyColor: STORY_COLORS.neutral,
            numberColor: STORY_COLORS.market,
            caption: "Polymarket",
            integer: false
        },
        {
            value: stats.actualWins,
            label: "Recorded Democratic victories",
            color: STORY_COLORS.democrat,
            emptyColor: STORY_COLORS.republican,
            numberColor: STORY_COLORS.text,
            caption: "Blue: Democrat · Red: Republican",
            integer: true
        }
    ];


    // Update the graphic whenever a new scroll step
    // enters the viewport.
    function update(stepIndex, animate = true) {

        const step = steps[stepIndex];

        if (!step) return;

        const duration = animate
            ? storyDuration(750)
            : 0;

        label.text(step.label);
        caption.text(step.caption);

        svg.attr(
            "aria-label",
            `${step.label}: ${step.integer
                ? step.value
                : step.value.toFixed(1)}`
        );

        // Animate the numerical counter.
        number.interrupt()
            .transition()
            .duration(duration)
            .attr("fill", step.numberColor)
            .tween("number", function() {

                const interpolate = d3.interpolateNumber(
                    displayedValue,
                    step.value
                );

                return t => {

                    displayedValue = interpolate(t);

                    this.textContent = step.integer
                        ? Math.round(displayedValue)
                        : displayedValue.toFixed(1);

                };

            });

        // Animate each circle's fractional fill.
        gradients.each(function(d) {

            const gradient = d3.select(this);

            const fraction = Math.max(
                0,
                Math.min(1, step.value - d.index)
            );

            const offset = `${fraction * 100}%`;

            gradient.selectAll(
                ".filled-start, .filled-end"
            )
                .interrupt()
                .transition()
                .duration(duration)
                .attr("stop-color", step.color);

            gradient.selectAll(
                ".empty-start, .empty-end"
            )
                .interrupt()
                .transition()
                .duration(duration)
                .attr("stop-color", step.emptyColor);

            gradient.selectAll(
                ".filled-end, .empty-start"
            )
                .interrupt()
                .transition()
                .duration(duration)
                .attr("offset", offset);

        });

        // A subtle staggered reveal.
        dots.interrupt()
            .transition()
            .delay(d => animate
                ? storyDuration(d.index * 8)
                : 0
            )
            .duration(storyDuration(250))
            .attr("r", radius);

    }

    update(0, false);

    return update;
}


// ========================================
// State-level story
// ========================================

function createRaceStory(races) {

    const selectedStates = [
        "KS",
        "TX",
        "IA",
        "NC"
    ];

    const data = selectedStates.map(state =>
        races.find(d => d.state === state)
    );

    if (data.some(d => !d)) {
        throw new Error(
            "One or more story states are missing."
        );
    }

    const container = d3.select("#race-story-graphic");

    container.selectAll("*").remove();

    const width = 620;
    const height = 450;

    const margin = {
        top: 85,
        right: 48,
        bottom: 85,
        left: 135
    };

    const plotWidth =
        width - margin.left - margin.right;

    const plotHeight =
        height - margin.top - margin.bottom;

    const svg = container.append("svg")
        .attr("viewBox", `0 0 ${width} ${height}`)
        .attr("role", "img")
        .attr(
            "aria-label",
            "Comparing election forecasts in Kansas, Texas, Iowa and North Carolina"
        );

    const g = svg.append("g")
        .attr(
            "transform",
            `translate(${margin.left},${margin.top})`
        );

    const x = d3.scaleLinear()
        .domain([0, 1])
        .range([0, plotWidth]);

    const y = d3.scalePoint()
        .domain(selectedStates)
        .range([30, plotHeight - 30]);

    // Vertical gridlines.
    g.selectAll(".story-gridline")
        .data([0, 0.25, 0.5, 0.75, 1])
        .join("line")
        .attr("class", "story-gridline")
        .attr("x1", d => x(d))
        .attr("x2", d => x(d))
        .attr("y1", 0)
        .attr("y2", plotHeight)
        .attr("stroke", "#d9d7d2")
        .attr(
            "stroke-dasharray",
            d => d === 0.5 ? "5,4" : null
        );

    // Probability axis.
    g.append("g")
        .attr("class", "story-axis")
        .call(
            d3.axisTop(x)
                .tickValues([0, 0.25, 0.5, 0.75, 1])
                .tickFormat(d3.format(".0%"))
                .tickSize(0)
        )
        .call(g => g.select(".domain").remove());

    g.append("text")
        .attr("class", "story-caption")
        .attr("x", plotWidth / 2)
        .attr("y", -38)
        .attr("text-anchor", "middle")
        .text("Probability of a Democratic victory");

    // Create a group for every state.
    const rows = g.selectAll(".story-row")
        .data(data)
        .join("g")
        .attr("class", "story-row")
        .attr(
            "transform",
            d => `translate(0,${y(d.state)})`
        );

    rows.append("text")
        .attr("class", "story-state-label")
        .attr("x", -18)
        .attr("text-anchor", "end")
        .attr("dominant-baseline", "middle")
        .text(d => STATE_NAMES[d.state]);

    // Line connecting the two forecasts.
    const connectors = rows.append("line")
        .attr("x1", d => x(d.fundamentals_probability))
        .attr("x2", d => x(d.fundamentals_probability))
        .attr("stroke", "#bdbab5")
        .attr("stroke-width", 2.5)
        .attr("opacity", 0);

    // Statistical model dots.
    const modelDots = rows.append("circle")
        .attr("cx", d => x(d.fundamentals_probability))
        .attr("r", 7)
        .attr("fill", STORY_COLORS.model);

    // Market dots initially overlap the model dots.
    const marketDots = rows.append("circle")
        .attr("cx", d => x(d.fundamentals_probability))
        .attr("r", 7)
        .attr("fill", STORY_COLORS.market)
        .attr("opacity", 0);

    // Probability labels.
    const modelLabels = rows.append("text")
        .attr("class", "story-probability")
        .attr("x", d => x(d.fundamentals_probability))
        .attr("y", -14)
        .attr("text-anchor", "middle")
        .attr("fill", STORY_COLORS.model)
        .text(d => d3.format(".1%")(
            d.fundamentals_probability
        ));

    const marketLabels = rows.append("text")
        .attr("class", "story-probability")
        .attr("x", d => x(d.market_probability))
        .attr("y", 22)
        .attr("text-anchor", "middle")
        .attr("fill", STORY_COLORS.market)
        .attr("opacity", 0)
        .text(d => d3.format(".1%")(
            d.market_probability
        ));

    // Recorded election outcome.
    const outcomes = rows.append("text")
        .attr("class", "story-outcome")
        .attr("x", plotWidth)
        .attr("y", -15)
        .attr("text-anchor", "end")
        .attr(
            "fill",
            d => d.actual_outcome === 1
                ? STORY_COLORS.democrat
                : STORY_COLORS.republican
        )
        .attr("opacity", 0)
        .text(d => d.actual_outcome === 1
            ? "Democrat won"
            : "Republican won"
        );

    // Legend.
    const legend = svg.append("g")
        .attr(
            "transform",
            `translate(${margin.left},${height - 30})`
        );

    legend.append("circle")
        .attr("r", 5)
        .attr("fill", STORY_COLORS.model);

    legend.append("text")
        .attr("class", "story-legend")
        .attr("x", 12)
        .attr("dominant-baseline", "middle")
        .text("Political & economic model");

    const marketLegend = legend.append("g")
        .attr("transform", "translate(220,0)")
        .attr("opacity", 0);

    marketLegend.append("circle")
        .attr("r", 5)
        .attr("fill", STORY_COLORS.market);

    marketLegend.append("text")
        .attr("class", "story-legend")
        .attr("x", 12)
        .attr("dominant-baseline", "middle")
        .text("Polymarket");

    const steps = [
        { revealMarket: false, focus: null },
        { revealMarket: true, focus: "KS" },
        { revealMarket: true, focus: "TX" },
        { revealMarket: true, focus: "NC" },
        {
            revealMarket: true,
            focus: null,
            revealOutcomes: true
        }
    ];


    // Update the graphic as the reader scrolls.
    function update(stepIndex, animate = true) {

        const step = steps[stepIndex];

        if (!step) return;

        const duration = animate
            ? storyDuration(650)
            : 0;

        // Highlight the state being discussed.
        rows.interrupt()
            .transition()
            .duration(duration)
            .attr("opacity", d =>
                !step.focus || d.state === step.focus
                    ? 1
                    : 0.16
            );

        // Animate market dots into position.
        marketDots.interrupt()
            .transition()
            .duration(duration)
            .attr("cx", d =>
                step.revealMarket
                    ? x(d.market_probability)
                    : x(d.fundamentals_probability)
            )
            .attr("opacity", step.revealMarket ? 1 : 0);

        connectors.interrupt()
            .transition()
            .duration(duration)
            .attr("x2", d =>
                step.revealMarket
                    ? x(d.market_probability)
                    : x(d.fundamentals_probability)
            )
            .attr("opacity", step.revealMarket ? 1 : 0);

        marketLabels.interrupt()
            .transition()
            .duration(duration)
            .attr("opacity", step.revealMarket ? 1 : 0);

        marketLegend.interrupt()
            .transition()
            .duration(duration)
            .attr("opacity", step.revealMarket ? 1 : 0);

        outcomes.interrupt()
            .transition()
            .duration(duration)
            .attr("opacity", step.revealOutcomes ? 1 : 0);

        modelLabels.interrupt()
            .transition()
            .duration(duration)
            .attr("opacity", step.revealOutcomes ? 0 : 1);

        marketLabels
            .transition()
            .duration(duration)
            .attr(
                "opacity",
                step.revealMarket && !step.revealOutcomes
                    ? 1
                    : 0
            );

        // Enlarge dots in the highlighted state.
        modelDots.interrupt()
            .transition()
            .duration(duration)
            .attr("r", d =>
                d.state === step.focus ? 9 : 7
            );

        marketDots
            .transition()
            .duration(duration)
            .attr("r", d =>
                d.state === step.focus ? 9 : 7
            );

    }

    update(0, false);

    return update;
}


// ========================================
// Scrollama initialization
// ========================================

function connectScrollStory(selector, update) {

    const steps = d3.selectAll(
        `${selector} .scroll-step`
    );

    // Fallback if the Scrollama CDN fails.
    if (typeof scrollama !== "function") {

        steps.classed("is-active", true);

        update(steps.size() - 1, false);

        return;

    }

    const scroller = scrollama();

    steps.classed(
        "is-active",
        (_, i) => i === 0
    );

    scroller.setup({
        step: `${selector} .scroll-step`,
        offset: window.innerWidth <= 800 ? 0.72 : 0.5,
        debug: false
    })
    .onStepEnter(response => {

        steps.classed(
            "is-active",
            (_, i) => i === response.index
        );

        update(response.index);

    });

    storyScrollers.push(scroller);
}


// ========================================
// Initialize all scrollytelling sequences
// ========================================

function initializeScrolly(races, metrics) {

    // Clean up existing observers if reinitialized.
    storyScrollers.forEach(scroller => {
        scroller.destroy();
    });

    storyScrollers = [];

    const stats = getStoryStats(races, metrics);

    populateStoryText(races, stats);

    const updateOpening = createOpeningStory(stats);

    const updateRaces = createRaceStory(races);

    connectScrollStory(
        "#opening-scrolly",
        updateOpening
    );

    connectScrollStory(
        "#race-scrolly",
        updateRaces
    );
}


// ========================================
// Responsive scroll observers
// ========================================

function resizeScrolly() {

    storyScrollers.forEach(scroller => {
        scroller.resize();
    });

}
