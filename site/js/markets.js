
// ========================================
// Prediction market utilities
// ========================================

const MARKET_COLORS = {
    model: "#527fa8",
    market: "#287d70",
    positive: "#287d70",
    negative: "#b66b60",
    neutral: "#686868"
};


// Format a probability as a percentage.
function marketPercent(value) {
    return d3.format(".1%")(value);
}


// Format a dollar amount as cents.
function formatCents(value, signed = false) {

    const cents = value * 100;

    const prefix = signed && cents > 0
        ? "+"
        : "";

    return `${prefix}${cents.toFixed(1)}¢`;

}


// Format a hypothetical profit or loss.
function formatPayoff(value) {

    const sign = value >= 0 ? "+" : "−";

    return `${sign}$${Math.abs(value).toFixed(3)}`;

}


// Return a transition duration that respects
// the user's reduced-motion preference.
function marketDuration(duration = 450) {

    return window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches ? 0 : duration;

}


// ========================================
// Contract price explainer
// ========================================

function createContractExplainer() {

    const container = d3.select("#contract-explainer");

    container.selectAll("*").remove();

    const widget = container.append("div")
        .attr("class", "market-widget");

    widget.append("h3")
        .text("Will a Democrat win the Kansas Senate election?");


    // ------------------------------------
    // Price and implied probability
    // ------------------------------------

    const values = widget.append("div")
        .attr("class", "contract-values");

    const priceColumn = values.append("div")
        .attr("class", "contract-value");

    priceColumn.append("span")
        .attr("class", "market-small-label")
        .text("YES contract price");

    const priceValue = priceColumn.append("span")
        .attr(
            "class",
            "market-large-value contract-price"
        );

    const probabilityColumn = values.append("div")
        .attr("class", "contract-value");

    probabilityColumn.append("span")
        .attr("class", "market-small-label")
        .text("Market-implied probability");

    const probabilityValue = probabilityColumn
        .append("span")
        .attr("class", "market-large-value");


    // ------------------------------------
    // Interactive contract price slider
    // ------------------------------------

    const sliderWrapper = widget.append("div")
        .attr("class", "contract-slider-wrapper");

    sliderWrapper.append("label")
        .attr("class", "market-small-label")
        .attr("for", "contract-price-slider")
        .text("Adjust the hypothetical contract price");

    const slider = sliderWrapper.append("input")
        .attr("id", "contract-price-slider")
        .attr("class", "contract-slider")
        .attr("type", "range")
        .attr("min", 1)
        .attr("max", 99)
        .attr("step", 0.5)
        .property("value", 40);

    const endpoints = sliderWrapper.append("div")
        .attr("class", "slider-endpoints");

    endpoints.append("span").text("1¢");
    endpoints.append("span").text("99¢");


    // ------------------------------------
    // Potential contract payoffs
    // ------------------------------------

    const payoffs = widget.append("div")
        .attr("class", "contract-payoffs");

    const winningRow = payoffs.append("div")
        .attr("class", "market-detail-row");

    winningRow.append("span")
        .text("Net payoff if YES wins");

    const winningPayoff = winningRow.append("strong")
        .attr("class", "payoff-positive");

    const losingRow = payoffs.append("div")
        .attr("class", "market-detail-row");

    losingRow.append("span")
        .text("Net payoff if YES loses");

    const losingPayoff = losingRow.append("strong")
        .attr("class", "payoff-negative");

    const explanation = widget.append("p")
        .attr("class", "market-explanation")
        .attr("aria-live", "polite");


    // ------------------------------------
    // Update the explainer
    // ------------------------------------

    function update(priceInCents) {

        // Convert cents into a dollar price.
        const price = priceInCents / 100;

        // The market-implied probability is
        // approximated by the contract price.
        const impliedProbability = price;

        // Net payoff after subtracting purchase cost.
        const profitIfWin = 1 - price;
        const lossIfLose = -price;

        priceValue.text(
            formatCents(price)
        );

        probabilityValue.text(
            marketPercent(impliedProbability)
        );

        winningPayoff.text(
            formatPayoff(profitIfWin)
        );

        losingPayoff.text(
            formatPayoff(lossIfLose)
        );

        // Fill the slider according to its current value.
        const sliderPosition =
            ((priceInCents - 1) / 98) * 100;

        slider.style(
            "background",
            `linear-gradient(
                to right,
                ${MARKET_COLORS.market} 0%,
                ${MARKET_COLORS.market} ${sliderPosition}%,
                #d9d7d2 ${sliderPosition}%,
                #d9d7d2 100%
            )`
        );

        slider.attr(
            "aria-valuetext",
            `${priceInCents.toFixed(1)} cents`
        );

        explanation.text(
            `At this price, a YES contract costs ` +
            `${formatCents(price)} and pays $1 if ` +
            `the Democrat wins. A higher contract price ` +
            `implies a higher estimated probability, ` +
            `but also a smaller potential net profit.`
        );

    }


    // Update immediately when the slider moves.
    slider.on("input", function() {

        update(Number(this.value));

    });

    // Initial state.
    update(40);

}


// ========================================
// Calculate model-implied expected value
// ========================================

function calculateMarketEdge(race) {

    const modelProbability =
        race.fundamentals_probability;

    const marketPrice =
        race.market_probability;

    const outcome =
        race.actual_outcome;

    // Expected net payoff for a YES contract:
    // p(1 - c) + (1 - p)(-c) = p - c
    const yesEV =
        modelProbability - marketPrice;

    // For an ideal complementary NO contract,
    // the assumed price is 1 - YES price.
    const noPrice =
        1 - marketPrice;

    const noEV =
        (1 - modelProbability) - noPrice;

    // Hypothetical realized net payoffs.
    const yesPayoff =
        outcome - marketPrice;

    const noPayoff =
        (1 - outcome) - noPrice;

    // Identify the direction favored by the model.
    const preferredSide =
        Math.abs(yesEV) < 1e-10
            ? "Neither"
            : yesEV > 0
                ? "YES"
                : "NO";

    const preferredPayoff =
        preferredSide === "YES"
            ? yesPayoff
            : preferredSide === "NO"
                ? noPayoff
                : 0;

    return {
        modelProbability,
        marketPrice,
        noPrice,
        outcome,
        yesEV,
        noEV,
        yesPayoff,
        noPayoff,
        preferredSide,
        preferredPayoff
    };

}


// ========================================
// Expected value explorer
// ========================================

function createEdgeExplorer(races) {

    const container = d3.select("#edge-explorer");

    container.selectAll("*").remove();

    const widget = container.append("div")
        .attr("class", "market-widget");

    widget.append("h3")
        .text("Where did the model disagree with the market?");


    // ------------------------------------
    // State selector
    // ------------------------------------

    const sortedRaces = [...races].sort((a, b) =>

        d3.ascending(
            STATE_NAMES[a.state] || a.state,
            STATE_NAMES[b.state] || b.state
        )

    );

    widget.append("label")
        .attr("class", "market-small-label")
        .attr("for", "edge-state-selector")
        .style("display", "block")
        .style("margin-bottom", "8px")
        .text("Select a Senate race");

    const selector = widget.append("select")
        .attr("id", "edge-state-selector")
        .attr("class", "edge-selector");

    selector.selectAll("option")
        .data(sortedRaces)
        .join("option")
        .attr("value", d => d.state)
        .text(d => STATE_NAMES[d.state] || d.state);


    // ------------------------------------
    // Probability comparison bars
    // ------------------------------------

    const probabilitySection = widget.append("div")
        .attr("class", "edge-probabilities");

    probabilitySection.append("div")
        .attr("class", "market-small-label")
        .text("Probability of a Democratic victory");

    const barData = [
        {
            key: "model",
            label: "Political & economic model",
            color: MARKET_COLORS.model
        },
        {
            key: "market",
            label: "Polymarket",
            color: MARKET_COLORS.market
        }
    ];

    const probabilityRows = probabilitySection
        .selectAll(".edge-probability-row")
        .data(barData)
        .join("div")
        .attr("class", "edge-probability-row");

    const headers = probabilityRows.append("div")
        .attr("class", "edge-probability-header");

    headers.append("span")
        .text(d => d.label);

    headers.append("strong")
        .attr("class", "edge-probability-value");

    const tracks = probabilityRows.append("div")
        .attr("class", "edge-track");

    tracks.append("div")
        .attr("class", "edge-fill")
        .style("background", d => d.color)
        .style("width", "0%");

    const axis = probabilitySection.append("div")
        .attr("class", "edge-axis");

    axis.selectAll("span")
        .data(["0%", "25%", "50%", "75%", "100%"])
        .join("span")
        .text(d => d);


    // ------------------------------------
    // Model-implied expected values
    // ------------------------------------

    const results = widget.append("div")
        .attr("class", "edge-results");

    const yesResult = results.append("div")
        .attr("class", "edge-result");

    yesResult.append("span")
        .attr("class", "market-small-label")
        .text("Expected value of YES");

    const yesValue = yesResult.append("span")
        .attr("class", "market-large-value");

    const noResult = results.append("div")
        .attr("class", "edge-result");

    noResult.append("span")
        .attr("class", "market-small-label")
        .text("Expected value of NO");

    const noValue = noResult.append("span")
        .attr("class", "market-large-value");


    // ------------------------------------
    // Recorded outcome and hypothetical payoff
    // ------------------------------------

    const outcomeSection = widget.append("div")
        .attr("class", "edge-outcome");

    const preferredRow = outcomeSection.append("div")
        .attr("class", "market-detail-row");

    preferredRow.append("span")
        .text("Model-favored contract");

    const preferredValue = preferredRow.append("strong");

    const winnerRow = outcomeSection.append("div")
        .attr("class", "market-detail-row");

    winnerRow.append("span")
        .text("Recorded election winner");

    const winnerValue = winnerRow.append("strong");

    const payoffRow = outcomeSection.append("div")
        .attr("class", "market-detail-row");

    payoffRow.append("span")
        .text("Hypothetical net payoff");

    const payoffValue = payoffRow.append("strong");

    const interpretation = widget.append("p")
        .attr("class", "edge-interpretation")
        .attr("aria-live", "polite");

    const outcomeNote = widget.append("p")
        .attr("class", "edge-outcome-note");

    widget.append("p")
        .attr("class", "edge-outcome-note")
        .text(
            "The NO price is assumed to equal 1 minus " +
            "the recorded YES price. Actual executable " +
            "prices may differ because of bid-ask spreads, " +
            "liquidity and transaction costs. This is not " +
            "a trading backtest."
        );


    // ------------------------------------
    // Update the selected race
    // ------------------------------------

    function update(state, animate = true) {

        const race = races.find(
            d => d.state === state
        );

        if (!race) return;

        const edge = calculateMarketEdge(race);

        const stateName =
            STATE_NAMES[state] || state;

        const probabilities = {
            model: edge.modelProbability,
            market: edge.marketPrice
        };

        // Update the probability labels.
        probabilityRows
            .select(".edge-probability-value")
            .text(d =>
                marketPercent(probabilities[d.key])
            );

        // Animate the probability bars.
        probabilityRows
            .select(".edge-fill")
            .interrupt()
            .transition()
            .duration(
                animate ? marketDuration(450) : 0
            )
            .style(
                "width",
                d => `${probabilities[d.key] * 100}%`
            );


        // Update expected value estimates.
        yesValue
            .text(formatCents(edge.yesEV, true))
            .style(
                "color",
                edge.yesEV > 0
                    ? MARKET_COLORS.positive
                    : edge.yesEV < 0
                        ? MARKET_COLORS.negative
                        : MARKET_COLORS.neutral
            );

        noValue
            .text(formatCents(edge.noEV, true))
            .style(
                "color",
                edge.noEV > 0
                    ? MARKET_COLORS.positive
                    : edge.noEV < 0
                        ? MARKET_COLORS.negative
                        : MARKET_COLORS.neutral
            );


        // Display the contract favored by the model.
        const preferredLabel =
            edge.preferredSide === "YES"
                ? "YES — Democrat wins"
                : edge.preferredSide === "NO"
                    ? "NO — Democrat loses"
                    : "Neither";

        preferredValue.text(preferredLabel);


        // Display the recorded election outcome.
        winnerValue
            .text(
                edge.outcome === 1
                    ? "Democrat"
                    : "Republican"
            )
            .style(
                "color",
                edge.outcome === 1
                    ? COLORS.democrat
                    : COLORS.republican
            );


        // Display the hypothetical payoff from one
        // contract on the model-favored side.
        payoffValue
            .text(
                edge.preferredSide === "Neither"
                    ? "No position"
                    : formatPayoff(edge.preferredPayoff)
            )
            .style(
                "color",
                edge.preferredPayoff > 0
                    ? MARKET_COLORS.positive
                    : edge.preferredPayoff < 0
                        ? MARKET_COLORS.negative
                        : MARKET_COLORS.neutral
            );


        // --------------------------------
        // Generate a narrative interpretation
        // --------------------------------

        const gap = Math.abs(
            edge.modelProbability - edge.marketPrice
        ) * 100;

        let message;

        if (edge.preferredSide === "Neither") {

            message =
                `In ${stateName}, the model and market ` +
                `assigned the same probability. Under ` +
                `the model's assumptions, neither contract ` +
                `offered a positive expected value.`;

        } else {

            const direction =
                edge.modelProbability > edge.marketPrice
                    ? "higher"
                    : "lower";

            const pricing =
                edge.preferredSide === "YES"
                    ? "underpriced"
                    : "overpriced";

            message =
                `In ${stateName}, the statistical model's ` +
                `estimated probability was ${gap.toFixed(1)} ` +
                `percentage points ${direction} than ` +
                `Polymarket's. Under the model's assumptions, ` +
                `the YES contract appeared ${pricing}. `;

            if (edge.preferredPayoff > 0) {

                message +=
                    `A hypothetical position on the ` +
                    `model-favored side would have produced ` +
                    `a positive net payoff in this race. ` +
                    `However, one successful outcome does ` +
                    `not establish a genuine forecasting edge.`;

            } else if (edge.preferredPayoff < 0) {

                message +=
                    `However, the recorded election outcome ` +
                    `would have resulted in a loss on that ` +
                    `position. The apparent expected value ` +
                    `depended on the accuracy of the model's ` +
                    `probability estimate.`;

            } else {

                message +=
                    `The hypothetical position would have ` +
                    `produced no net payoff.`;

            }

        }

        interpretation.text(message);


        // --------------------------------
        // Communicate outcome verification
        // --------------------------------

        if (race.outcome_final_verified === true ||
            race.outcome_final_verified === 1 ||
            String(race.outcome_final_verified)
                .toLowerCase() === "true") {

            outcomeNote.text(
                "Outcome based on a verified official final result."
            );

        } else {

            outcomeNote.text(
                "The recorded outcome may rely on provisional " +
                "official results or an independently reported " +
                "race call. See the methodology for details."
            );

        }

    }


    // Update whenever a different state is selected.
    selector.on("change", function() {

        update(this.value);

    });


    // Start with Kansas because it illustrates
    // a substantial forecasting disagreement.
    const initialState = races.some(d => d.state === "KS")
        ? "KS"
        : sortedRaces[0].state;

    selector.property("value", initialState);

    update(initialState, false);

}


// ========================================
// Initialize prediction market interactives
// ========================================

function initializeMarkets(races) {

    createContractExplainer();

    createEdgeExplorer(races);

    console.log(
        "Prediction market interactives initialized."
    );

}
