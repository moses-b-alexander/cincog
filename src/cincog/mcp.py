"""Custom stdio MCP authoring/execution interface over the same Python API."""
import argparse
import asyncio
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from .authoring import PLAN_SCHEMA, default_plan, freeze_plan, plan_preview, propose_plan
from .jobs import LocalJobs
from .preview import reward_preview as preview_rewards


def create_server(output_root):
    jobs = LocalJobs(output_root)
    server = FastMCP("Cincog", instructions="Author and run local coordination experiments. Validate and show the resolved plan before starting. All participant decisions use local Ollama. No external message-delivery tools are exposed.")

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def experiment_schema() -> dict:
        """Get the registered case, structural schema and example plan; no model calls."""
        return {"schema": PLAN_SCHEMA, "example": default_plan(), "cases": ["c2_count_gap_normal"]}

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def experiment_validate(plan: dict) -> dict:
        """Preview run counts, terminal rules and per-cycle usage; unbounded totals are null."""
        return plan_preview(plan)

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False))
    async def experiment_propose(prompt: str, base: dict | None = None, author_model: str | None = None) -> dict:
        """Use local Ollama to turn plaintext into a recorded data-only draft; does not run participants."""
        from .ollama import OllamaClient, OllamaConfig
        client = OllamaClient(OllamaConfig(model=author_model, num_ctx=8192, num_predict=1536, temperature=0)) if author_model else None
        return await asyncio.to_thread(propose_plan, prompt, base=base, client=client)

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def experiment_freeze(plan: dict) -> dict:
        """Validate an explicitly edited plan and return its new content identity; does not run agents."""
        return freeze_plan(plan)

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False))
    async def experiment_start(plan: dict) -> dict:
        """Start an authorized plan as a local job; returns immediately with id for status/cancel."""
        return await asyncio.to_thread(jobs.start, plan)

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    async def experiment_status(job_id: str) -> dict:
        """Read local job status and artifact paths without invoking agents."""
        return await asyncio.to_thread(jobs.status, job_id)

    @server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False))
    async def experiment_cancel(job_id: str) -> dict:
        """Request cooperative cancellation at the next phase boundary."""
        return await asyncio.to_thread(jobs.cancel, job_id)

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def reward_preview(mean: float, sd: float = 2.0, lower: float | None = None,
                       upper: float | None = None, seed: int = 0, cycle: int = 1,
                       site: str = "reward_preview", actor_weights: dict[str, float] | None = None) -> dict:
        """Preview a normal measurement and optional linear actor rewards; no model calls or run mutation.

        Supply the mean from case logic. Bounds clip the sampled measurement.
        Actor weights map the same draw to rewards (e.g. offense +1, defense -1).
        """
        return preview_rewards(mean, sd=sd, lower=lower, upper=upper, seed=seed,
                               cycle=cycle, site=site, actor_weights=actor_weights)

    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path("runs/mcp-jobs"))
    args = parser.parse_args()
    create_server(args.output_root).run(transport="stdio")
