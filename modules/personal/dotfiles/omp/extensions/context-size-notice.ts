import type { ExtensionAPI } from "@oh-my-pi/pi-coding-agent";

// An agent cannot see the size of its context window, and the rollover decision is the
// agent's (rules/context-rollover.md holds the policy and these two limits).
const NOTICE_TOKENS = 300_000;
const TARGET_TOKENS = 384_000;
const REPEAT_TOKENS = 64_000;

export default function contextSizeNotice(pi: ExtensionAPI) {
	// omp runs the factory once per session, so each agent counts its own window.
	let nextNotice = NOTICE_TOKENS;

	pi.on("turn_end", (event, ctx) => {
		const tokens = ctx.getContextUsage()?.tokens;
		if (tokens === undefined) return;
		if (tokens < NOTICE_TOKENS) {
			nextNotice = NOTICE_TOKENS;
			return;
		}
		// A note after a final reply would start a new turn. Hold it for the next tool turn,
		// where the run continues and the note joins the next request.
		if (tokens < nextNotice || event.toolResults.length === 0) return;
		if (!pi.getActiveTools().includes("new_context")) return;
		nextNotice = tokens < TARGET_TOKENS ? TARGET_TOKENS : tokens + REPEAT_TOKENS;

		const size = `about ${Math.round(tokens / 1000)}k tokens`;
		const content =
			tokens < TARGET_TOKENS
				? `Context window: ${size}. The target limit is 384k. Update context_notes and call new_context at the next natural cutover point.`
				: `Context window: ${size}, past the 384k target. Update context_notes and call new_context at the next natural cutover point. Continue past that point only for a compelling reason, and roll over when the reason ends.`;
		pi.sendMessage({ customType: "context-size-notice", content, display: true }, { deliverAs: "aside" });
	});
}
