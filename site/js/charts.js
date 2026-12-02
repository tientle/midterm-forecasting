
// ========================================
// Shared chart utilities
// ========================================

const COLORS = {
    baseline: "#a1a1aa",
    fundamentals: "#527fa8",
    market: "#287d70",
    observed: "#303030",
    democrat: "#527fa8",
    republican: "#b66b60",
    muted: "#686868",
    border: "#d9d7d2"
};

const MODEL_INFO = {
    baseline: {
        label: "Historical voting model",
        description: "Uses a state's previous presidential voting margin to estimate election outcomes."
    },
    fundamentals: {
        label: "Political & economic model",
        description: "Uses historical voting patterns, incumbency, presidential party, election cycle and changes in unemployment."
    },
    market: {
        label: "Polymarket",
        description: "Uses probabilities implied by prediction market prices seven days before Election Day."
    }
};

const percent = d3.format(".1%");
const decimal = d3.format(".3f");

const STATE_NAMES = {
    AL: "Alabama",
    AR: "Arkansas",
    CO: "Colorado",
    DE: "Delaware",
    IA: "Iowa",
    IL: "Illinois",
    KS: "Kansas",
    KY: "Kentucky",
    LA: "Louisiana",
    MA: "Massachusetts",
    MI: "Michigan",
    MN: "Minnesota",
    MS: "Mississippi",
    MT: "Montana",
    NC: "North Carolina",
    NH: "New Hampshire",
    NJ: "New Jersey",
    NM: "New Mexico",
    OK: "Oklahoma",
    OR: "Oregon",
    RI: "Rhode Island",
    SC: "South Carolina",
    TN: "Tennessee",
    TX: "Texas",
    VA: "Virginia",
    WV: "West Virginia",
    WY: "Wyoming"
};


// Create a responsive SVG inside a chart container.
function createChart(selector, height, margin, description) {
    const container = d3.select(selector);

    // Clear existing content when redrawing.
    container.selectAll("*").remove();

    const width = container.node().clientWidth || 320;

    const svg = container.append("svg")
        .attr("viewBox", `0 0 ${width} ${height}`)
        .attr("role", "img")
        .attr("aria-label", description);

    const g = svg.append("g")
        .attr(
            "transform",
            `translate(${margin.left},${margin.top})`
        );

    return {
        container,
        svg,
        g,
        width: width - margin.left - margin.right,
        height: height - margin.top - margin.bottom
    };
}


// Add a shared chart legend with optional explanations.
function addLegend(container, items) {
    const legend = container.insert("div", "svg")
        .attr("class", "chart-legend");

    items.forEach(item => {
        const entry = legend.append("div")
            .attr("class", "legend-item");

        entry.append("span")
            .attr("class", "legend-dot")
            .style("background", item.color);

        entry.append("span")
            .text(item.label);

        // Clickable information popover.
        if (item.description) {
            const details = entry.append("details")
                .attr("class", "legend-info");

            details.append("summary")
                .attr("aria-label", `About ${item.label}`)
                .text("i");

            details.append("div")
                .attr("class", "legend-description")
                .text(item.description);
        }
    });
}


// Shorten model labels on smaller screens.
function formatModelLabel(label) {
    if (window.innerWidth >= 600) return label;

    if (label === MODEL_INFO.baseline.label)
        return "Historical";

    if (label === MODEL_INFO.fundamentals.label)
        return "Political & econ.";

    return label;
}


// ========================================
// Tooltip utilities
// ========================================

function showTooltip(event, d) {
    const tooltip = d3.select("#tooltip");

    tooltip.html("");

    tooltip.append("div")
        .attr("class", "tooltip-title")
        .text(STATE_NAMES[d.state] || d.state);

    tooltip.append("div")
        .attr("class", "annotation")
        .text("Probability of a Democratic victory");

    const values = [
        [
            MODEL_INFO.baseline.label,
            percent(d.model_A_probability)
        ],
        [
            MODEL_INFO.fundamentals.label,
            percent(d.fundamentals_probability)
        ],
        [
            MODEL_INFO.market.label,
            percent(d.market_probability)
        ]
    ];

    values.forEach(([label, value]) => {
        const row = tooltip.append("div")
            .attr("class", "tooltip-row");

        row.append("span").text(label);

        row.append("span")
            .attr("class", "tooltip-value")
            .text(value);
    });

    // Show the recorded election outcome.
    tooltip.append("div")
        .attr("class", "tooltip-outcome")
        .text(
            `Recorded winner: ${
                d.actual_outcome === 1
                    ? "Democrat"
                    : "Republican"
            }`
        );

    // Explain the difference between forecasts.
    const gap = (
        d.market_probability - d.fundamentals_probability
    ) * 100;

    tooltip.append("div")
        .attr("class", "tooltip-gap")
        .text(
            Math.abs(gap) < 0.05
                ? "The forecasts were nearly identical."
                : `Polymarket's probability was ${Math.abs(gap).toFixed(1)} percentage points ${
                    gap > 0 ? "higher" : "lower"
                } than the political & economic model's probability.`
        );

    tooltip.attr("hidden", null);

    moveTooltip(event);
}


function moveTooltip(event) {
    const tooltip = d3.select("#tooltip");
    const node = tooltip.node();

    const rect = node.getBoundingClientRect();

    // Support both pointer and keyboard interactions.
    const target = event.currentTarget.getBoundingClientRect();

    const pointerX = event.clientX ?? target.right;
    const pointerY = event.clientY ?? target.top;

    const x = Math.max(
        8,
        Math.min(
            pointerX + 14,
            window.innerWidth - rect.width - 8
        )
    );

    const y = Math.max(
        8,
        Math.min(
            pointerY + 14,
            window.innerHeight - rect.height - 8
        )
    );

    tooltip
        .style("left", `${x}px`)
        .style("top", `${y}px`);
}


function hideTooltip() {
    d3.select("#tooltip").attr("hidden", true);
}


// ========================================
// Chart 1: Expected Democratic victories
// ========================================

function drawExpectedWins(data) {

    // Summing probabilities gives the expected number of wins.
    const values = [
        {
            label: MODEL_INFO.baseline.label,
            value: d3.sum(data, d => d.model_A_probability),
            color: COLORS.baseline
        },
        {
            label: MODEL_INFO.fundamentals.label,
            value: d3.sum(data, d => d.fundamentals_probability),
            color: COLORS.fundamentals
        },
        {
            label: MODEL_INFO.market.label,
            value: d3.sum(data, d => d.market_probability),
            color: COLORS.market
        },
        {
            label: "Observed",
            value: d3.sum(data, d => d.actual_outcome),
            color: COLORS.observed
        }
    ];

    const margin = {
        top: 20,
        right: 48,
        bottom: 45,
        left: window.innerWidth < 600 ? 110 : 200
    };

    const chart = createChart(
        "#expected-wins",
        310,
        margin,
        "Expected and observed Democratic victories"
    );

    const { container, g, width, height } = chart;

    // Add model descriptions to the legend.
    addLegend(
        container,
        Object.keys(MODEL_INFO).map(key => ({
            ...MODEL_INFO[key],
            color: COLORS[key]
        }))
    );

    const x = d3.scaleLinear()
        .domain([0, data.length])
        .range([0, width]);

    const y = d3.scaleBand()
        .domain(values.map(d => d.label))
        .range([0, height])
        .padding(0.35);

    // Background gridlines.
    g.append("g")
        .attr("class", "grid")
        .attr("transform", `translate(0,${height})`)
        .call(
            d3.axisBottom(x)
                .ticks(5)
                .tickSize(-height)
                .tickFormat(() => "")
        );

    // Bars.
    g.selectAll(".win-bar")
        .data(values)
        .join("rect")
        .attr("class", "win-bar")
        .attr("x", 0)
        .attr("y", d => y(d.label))
        .attr("width", d => x(d.value))
        .attr("height", y.bandwidth())
        .attr("fill", d => d.color);

    // Direct value labels.
    g.selectAll(".value-label")
        .data(values)
        .join("text")
        .attr("class", "value-label")
        .attr("x", d => x(d.value) + 8)
        .attr("y", d => y(d.label) + y.bandwidth() / 2)
        .attr("dominant-baseline", "middle")
        .text(d =>
            d.label === "Observed"
                ? d.value
                : d.value.toFixed(1)
        );

    // Axes.
    g.append("g")
        .attr("class", "axis")
        .call(
            d3.axisLeft(y)
                .tickSize(0)
                .tickFormat(formatModelLabel)
        )
        .call(g => g.select(".domain").remove());

    g.append("g")
        .attr("class", "axis")
        .attr("transform", `translate(0,${height})`)
        .call(d3.axisBottom(x).ticks(5));

    g.append("text")
        .attr("class", "annotation")
        .attr("x", width / 2)
        .attr("y", height + 38)
        .attr("text-anchor", "middle")
        .text("Democratic victories");
}


// ========================================
// Chart 2: Brier score comparison
// ========================================

function drawBrierComparison(metrics) {

    const labels = {
        "Model A": MODEL_INFO.baseline.label,
        "Model B": MODEL_INFO.fundamentals.label,
        "Polymarket": MODEL_INFO.market.label
    };

    const colors = {
        "Model A": COLORS.baseline,
        "Model B": COLORS.fundamentals,
        "Polymarket": COLORS.market
    };

    const values = metrics
        .filter(d => d.subset === "all_races")
        .map(d => ({
            label: labels[d.model],
            value: d.brier_score,
            color: colors[d.model]
        }));

    const margin = {
        top: 20,
        right: 55,
        bottom: 45,
        left: window.innerWidth < 600 ? 110 : 200
    };

    const { container, g, width, height } = createChart(
        "#brier-comparison",
        250,
        margin,
        "Brier scores for the three forecasting approaches"
    );

    addLegend(
        container,
        Object.keys(MODEL_INFO).map(key => ({
            ...MODEL_INFO[key],
            color: COLORS[key]
        }))
    );

    const x = d3.scaleLinear()
        .domain([0, d3.max(values, d => d.value) * 1.15])
        .nice()
        .range([0, width]);

    const y = d3.scaleBand()
        .domain(values.map(d => d.label))
        .range([0, height])
        .padding(0.4);

    // Background gridlines.
    g.append("g")
        .attr("class", "grid")
        .attr("transform", `translate(0,${height})`)
        .call(
            d3.axisBottom(x)
                .ticks(4)
                .tickSize(-height)
                .tickFormat(() => "")
        );

    // Bars.
    g.selectAll(".brier-bar")
        .data(values)
        .join("rect")
        .attr("class", "brier-bar")
        .attr("x", 0)
        .attr("y", d => y(d.label))
        .attr("width", d => x(d.value))
        .attr("height", y.bandwidth())
        .attr("fill", d => d.color);

    // Direct value labels.
    g.selectAll(".value-label")
        .data(values)
        .join("text")
        .attr("class", "value-label")
        .attr("x", d => x(d.value) + 8)
        .attr("y", d => y(d.label) + y.bandwidth() / 2)
        .attr("dominant-baseline", "middle")
        .text(d => decimal(d.value));

    // Axes.
    g.append("g")
        .attr("class", "axis")
        .call(
            d3.axisLeft(y)
                .tickSize(0)
                .tickFormat(formatModelLabel)
        )
        .call(g => g.select(".domain").remove());

    g.append("g")
        .attr("class", "axis")
        .attr("transform", `translate(0,${height})`)
        .call(d3.axisBottom(x).ticks(4));

    g.append("text")
        .attr("class", "annotation")
        .attr("x", width / 2)
        .attr("y", height + 38)
        .attr("text-anchor", "middle")
        .text("Brier score (lower is better)");
}


// ========================================
// Chart 3: State-level dumbbell chart
// ========================================

function drawStateComparison(data) {

    // Sort by market probability.
    const values = [...data].sort(
        (a, b) => b.market_probability - a.market_probability
    );

    const mobile = window.innerWidth < 600;

    const margin = {
        top: 40,
        right: mobile ? 22 : 110,
        bottom: 45,
        left: mobile ? 42 : 125
    };

    const chart = createChart(
        "#state-comparison",
        values.length * 32 + margin.top + margin.bottom,
        margin,
        "State-level comparison of Democratic victory probabilities"
    );

    const { container, g, width, height } = chart;

    // Interactive model descriptions.
    addLegend(container, [
        {
            ...MODEL_INFO.fundamentals,
            color: COLORS.fundamentals
        },
        {
            ...MODEL_INFO.market,
            color: COLORS.market
        }
    ]);

    const x = d3.scaleLinear()
        .domain([0, 1])
        .range([0, width]);

    const y = d3.scaleBand()
        .domain(values.map(d => d.state))
        .range([0, height])
        .padding(0.25);

    // Probability gridlines.
    g.append("g")
        .attr("class", "grid")
        .call(
            d3.axisTop(x)
                .ticks(4)
                .tickSize(-height)
                .tickFormat(() => "")
        );

    // Reference line at 50%.
    g.append("line")
        .attr("x1", x(0.5))
        .attr("x2", x(0.5))
        .attr("y1", 0)
        .attr("y2", height)
        .attr("stroke", COLORS.muted)
        .attr("stroke-dasharray", "4,4");

    g.append("g")
        .attr("class", "axis")
        .call(
            d3.axisTop(x)
                .ticks(4)
                .tickFormat(d3.format(".0%"))
        );

    // One group for each state.
    const rows = g.selectAll(".state-row")
        .data(values)
        .join("g")
        .attr("class", "state-row interactive")
        .attr(
            "transform",
            d => `translate(0,${y(d.state) + y.bandwidth() / 2})`
        )
        .attr("tabindex", 0)
        .attr("aria-label", d =>
            `${STATE_NAMES[d.state] || d.state}: ` +
            `${MODEL_INFO.fundamentals.label} ${percent(d.fundamentals_probability)}, ` +
            `Polymarket ${percent(d.market_probability)}, ` +
            `recorded winner ${d.actual_outcome === 1
                ? "Democrat"
                : "Republican"}`
        );

    // Invisible interaction area.
    rows.append("rect")
        .attr("x", -margin.left)
        .attr("y", -16)
        .attr("width", width + margin.left + margin.right)
        .attr("height", 32)
        .attr("fill", "transparent");

    // Connecting lines between the two forecasts.
    rows.append("line")
        .attr("x1", d => x(d.fundamentals_probability))
        .attr("x2", d => x(d.market_probability))
        .attr("stroke", COLORS.border)
        .attr("stroke-width", 2.5);

    // Political & economic model probability.
    rows.append("circle")
        .attr("cx", d => x(d.fundamentals_probability))
        .attr("r", 5)
        .attr("fill", COLORS.fundamentals);

    // Market probability.
    rows.append("circle")
        .attr("cx", d => x(d.market_probability))
        .attr("r", 5)
        .attr("fill", COLORS.market);

    // State names.
    rows.append("text")
        .attr("class", "state-label")
        .attr("x", -12)
        .attr("text-anchor", "end")
        .attr("dominant-baseline", "middle")
        .text(d =>
            mobile
                ? d.state
                : STATE_NAMES[d.state] || d.state
        );

    // Recorded outcome labels.
    rows.append("text")
        .attr("class", "state-label")
        .attr("x", width + 12)
        .attr("dominant-baseline", "middle")
        .style("fill", d =>
            d.actual_outcome === 1
                ? COLORS.democrat
                : COLORS.republican
        )
        .text(d =>
            mobile
                ? (d.actual_outcome === 1 ? "D" : "R")
                : (d.actual_outcome === 1
                    ? "Democrat"
                    : "Republican")
        );

    // Mouse, touch and keyboard interactions.
    rows
        .on("pointerenter", function(event, d) {
            d3.select(this).select("rect")
                .attr("fill", "#eae8e3");

            showTooltip(event, d);
        })
        .on("pointermove", moveTooltip)
        .on("pointerleave", function() {
            d3.select(this).select("rect")
                .attr("fill", "transparent");

            hideTooltip();
        })
        .on("focus", showTooltip)
        .on("blur", hideTooltip)
        .on("click", showTooltip)
        .on("keydown", function(event, d) {
            if (event.key === "Escape") {
                hideTooltip();
            }

            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                showTooltip(event, d);
            }
        });

    // Bottom probability axis.
    g.append("g")
        .attr("class", "axis")
        .attr("transform", `translate(0,${height})`)
        .call(
            d3.axisBottom(x)
                .ticks(4)
                .tickFormat(d3.format(".0%"))
        );

    g.append("text")
        .attr("class", "annotation")
        .attr("x", width / 2)
        .attr("y", height + 38)
        .attr("text-anchor", "middle")
        .text("Probability of a Democratic victory");
}


// ========================================
// Chart 4: Race-level error contributions
// ========================================

function drawErrorContributions(data) {

    // Positive values favor Polymarket.
    // Negative values favor the political & economic model.
    const values = data.map(d => ({
        ...d,
        errorDifference: -d.brier_improvement
    })).sort(
        (a, b) => b.errorDifference - a.errorDifference
    );

    const mobile = window.innerWidth < 600;

    const margin = {
        top: 35,
        right: 20,
        bottom: 45,
        left: mobile ? 42 : 125
    };

    const chart = createChart(
        "#error-contributions",
        values.length * 26 + margin.top + margin.bottom,
        margin,
        "Race-level differences in Brier error"
    );

    const { container, g, width, height } = chart;

    addLegend(container, [
        {
            label: "Political & economic model performed better",
            color: COLORS.fundamentals,
            description: "The political & economic model had a smaller squared probability error for this race."
        },
        {
            label: "Polymarket performed better",
            color: COLORS.market,
            description: "Polymarket had a smaller squared probability error for this race."
        }
    ]);

    const min = Math.min(
        -0.03,
        d3.min(values, d => d.errorDifference)
    );

    const max = Math.max(
        0.03,
        d3.max(values, d => d.errorDifference)
    );

    const x = d3.scaleLinear()
        .domain([min, max])
        .nice()
        .range([0, width]);

    const y = d3.scaleBand()
        .domain(values.map(d => d.state))
        .range([0, height])
        .padding(0.3);

    // Vertical reference gridlines.
    g.append("g")
        .attr("class", "grid")
        .call(
            d3.axisTop(x)
                .ticks(5)
                .tickSize(-height)
                .tickFormat(() => "")
        );

    // Zero line.
    g.append("line")
        .attr("x1", x(0))
        .attr("x2", x(0))
        .attr("y1", 0)
        .attr("y2", height)
        .attr("stroke", COLORS.observed);

    // Bars extend left or right of zero.
    g.selectAll(".error-bar")
        .data(values)
        .join("rect")
        .attr("class", "error-bar interactive")
        .attr("x", d => x(Math.min(0, d.errorDifference)))
        .attr("y", d => y(d.state))
        .attr(
            "width",
            d => Math.abs(x(d.errorDifference) - x(0))
        )
        .attr("height", y.bandwidth())
        .attr("fill", d =>
            d.errorDifference > 0
                ? COLORS.market
                : COLORS.fundamentals
        )
        .append("title")
        .text(d =>
            `${STATE_NAMES[d.state] || d.state}: ` +
            `Brier error difference ${decimal(d.errorDifference)}`
        );

    // State labels.
    g.append("g")
        .attr("class", "axis")
        .call(
            d3.axisLeft(y)
                .tickSize(0)
                .tickFormat(d =>
                    mobile ? d : STATE_NAMES[d] || d
                )
        )
        .call(g => g.select(".domain").remove());

    // Top axis.
    g.append("g")
        .attr("class", "axis")
        .call(d3.axisTop(x).ticks(5));

    // Bottom axis.
    g.append("g")
        .attr("class", "axis")
        .attr("transform", `translate(0,${height})`)
        .call(d3.axisBottom(x).ticks(5));

    g.append("text")
        .attr("class", "annotation")
        .attr("x", width / 2)
        .attr("y", height + 38)
        .attr("text-anchor", "middle")
        .text("Difference in Brier error");
}
