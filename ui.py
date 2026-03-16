import gradio as gr
import asyncio
import os
import glob
import world


async def run_agent_system(num_agents):

    # change number of agents dynamically
    world.HOW_MANY_AGENTS = num_agents

    # remove old ideas
    for file in glob.glob("idea*.md"):
        try:
            os.remove(file)
        except:
            pass

    status = "Running multi-agent system...\n"

    await world.main()

    ideas = []

    for i in range(1, num_agents + 1):
        filename = f"idea{i}.md"

        if os.path.exists(filename):
            with open(filename, "r", encoding="utf-8") as f:
                ideas.append(f"### Idea {i}\n\n{f.read()}")

    if not ideas:
        return "No ideas generated."

    return "\n\n---\n\n".join(ideas)


def generate_ideas(num_agents):
    return asyncio.run(run_agent_system(num_agents))


with gr.Blocks(title="Agentic Startup Factory") as demo:

    gr.Markdown(
        """
        #  Agentic AI Startup Idea Generator
        
        This system creates AI agents dynamically.
        Each agent generates a startup idea using **Agentic AI reasoning**.
        """
    )

    with gr.Row():

        num_agents = gr.Slider(
            minimum=1,
            maximum=20,
            value=5,
            step=1,
            label="Number of Agents"
        )

        generate_btn = gr.Button("Generate Startup Ideas")

    output = gr.Markdown()

    generate_btn.click(
        fn=generate_ideas,
        inputs=num_agents,
        outputs=output
    )

demo.launch()