AI Ethics Statement

This project was developed using AI-assisted tools for coding, asset creation, and documentation. All AI-generated content was reviewed, modified, and integrated by the developer to ensure originality and alignment with the project’s design goals.

AI tools were used as creative and technical assistants rather than replacements for independent work. All contributions from AI systems have been transparently acknowledged within the documentation.

No copyrighted material was intentionally replicated, and all generated assets were adapted to fit the unique context of the project. This project adheres to principles of fair use, academic integrity, and responsible AI-assisted development.
## Simple Top-Down Pygame (WASD + Pushable Box)

### Requirements
- Python 3.x
- `pygame`

### Install
```powershell
pip install -r requirements.txt
```

### Run
```powershell
python main.py
```

### Controls
- `W`, `A`, `S`, `D`: move around the grid.
- Pushing: walk into the box (`B`) to push it; boxes cannot move through walls.
- Pressure plates: tiles marked with `T` activate when a box is on them (they change color).
- Door: tiles marked with `D` stay closed (solid) until all plates are active AND all rotatable objects (`O`) are in the correct rotation; then it opens (becomes passable).
- Level exit: tiles marked with `E` trigger a transition to the next level when the player steps on them.
- Multiple levels are defined in `game_grid.py` as `LEVELS` (the game cycles through them).

Interaction
- Rotatable object: tiles marked with `O` can be rotated by pressing `E` while the player is adjacent (grid-neighbor) to the object.

### NPC Hero
- Tiles marked with `H` spawn a goblin NPC that moves randomly, can push boxes, and blocks the player (you cannot step onto the hero tile).



Reflection 1: Where did AI excel, and where did it mislead or limit you?

AI tools were highly effective in accelerating the development process, particularly in generating boilerplate code and helping implement core gameplay systems such as player movement, puzzle interactions, and UI elements. Using Cursor allowed me to quickly scaffold features that would normally take significantly longer to write from scratch. AI also helped identify bugs and suggest fixes, which improved my workflow efficiency during the limited timeframe of the game jam.

However, AI occasionally produced incorrect or overly generic solutions that did not fully align with my intended design. For example, some generated scripts lacked proper integration with other systems or introduced unintended behaviour, requiring manual debugging and adjustment. In some cases, AI misunderstood the context of my project, especially when prompts were unclear or lacked sufficient detail.

Overall, while AI was a powerful assistant for rapid prototyping, it still required careful oversight. It did not replace problem-solving but instead shifted my role toward refining, validating, and integrating generated outputs.

Reflection 2: How did AI alter your creative or technical process?

AI significantly changed both my creative and technical workflow by allowing me to iterate much faster on ideas. Instead of spending large amounts of time writing code from scratch, I was able to focus more on designing gameplay mechanics and refining the player experience. This was especially useful when experimenting with puzzle elements like pressure plates and rotating objects, where quick iteration is important.

Creatively, AI acted as a collaborator by suggesting ideas and solutions I might not have initially considered. This helped expand my approach to problem-solving, but it also required me to critically evaluate which suggestions aligned with my vision. Rather than blindly accepting outputs, I had to actively guide AI through clear prompts and refine its responses.

Technically, my role shifted from being purely a programmer to more of a systems integrator. I spent more time connecting different AI-generated scripts and ensuring they worked together cohesively. This highlighted the importance of understanding the underlying code, as relying on AI without comprehension would lead to errors and inefficiencies.

Reflection 3: What would you change about your collaboration with AI next time?

In future projects, I would improve how I structure and manage my prompts to get more accurate and consistent results from AI. I learned that providing clear context, including existing code and specific requirements, significantly improves the quality of AI-generated outputs. I would also make better use of documentation files such as plan.md and rules.md to maintain consistency across generated systems.

Additionally, I would adopt a more modular approach when working with AI-generated code. Breaking systems into smaller, well-defined components would make it easier to test, debug, and integrate features without conflicts. This would reduce issues caused by combining multiple AI-generated scripts.

I would also allocate more time for testing and validation. While AI speeds up development, it can introduce subtle bugs that require careful review. Treating AI outputs as drafts rather than final solutions would improve the overall quality of the project.

Overall, I would aim for a more structured and intentional collaboration with AI, rather than using it in a reactive or ad hoc manner.

Reflection 4: Ethical considerations (originality, transparency, fair use)

My use of AI in this project aimed to respect originality, transparency, and fair use. AI tools were used as assistants to generate code, assets, and ideas, but all outputs were reviewed, modified, and integrated by me. This ensured that the final product reflects my own design decisions rather than being entirely AI-generated.

I maintained transparency by documenting where AI was used throughout the development process, particularly in code generation and asset creation. This aligns with ethical practices in game development, where acknowledging tools and contributions is important.

In terms of fair use, I ensured that any AI-generated content did not replicate or directly copy existing copyrighted material. Instead, assets and code were generated based on prompts and adapted to fit the specific needs of the project.

While AI can blur the line between authorship and assistance, I remained actively involved in all stages of development, ensuring that the work remains original and representative of my skills as a game designer.

Reflection 5: Crediting AI-generated assets

Yes, AI-generated assets were credited appropriately within the project documentation. All tools used, including those for code, art, and sound generation, were clearly listed in the readme.md. This includes acknowledging platforms such as Cursor for coding assistance and other AI tools used for asset generation.

Crediting AI tools is important for transparency and academic integrity, especially in a project that explicitly focuses on AI-assisted workflows. By documenting these contributions, I ensured that it is clear which aspects of the project were supported by AI and which were manually created or modified.

In addition, I ensured that AI-generated assets were adapted and integrated into the project in a meaningful way, rather than used without consideration. This reinforces the idea that AI is a tool within the creative process, not a replacement for it.

Reflection 6: Ethical concerns when relying on AI

There were moments during development where relying on AI felt potentially questionable, particularly when generating large portions of code quickly. It raised concerns about whether I was fully engaging with the problem-solving process or simply accepting AI-generated solutions.

To address this, I made a conscious effort to understand and modify the generated code rather than using it as-is. This ensured that I maintained ownership of the work and developed my own skills alongside the use of AI.

Another concern was the possibility of AI generating content that unintentionally resembles existing work. To mitigate this, I ensured that all generated assets and systems were reviewed and adapted to fit my unique game concept.

These moments highlighted the importance of balancing efficiency with responsibility when using AI tools in creative and technical work.

Reflection 7: Ensuring responsible and authentic AI use in future

To ensure responsible and authentic use of AI in future projects, I will focus on maintaining active involvement in all stages of development. This includes understanding, modifying, and validating all AI-generated outputs rather than relying on them passively.

I will also prioritise transparency by clearly documenting AI usage and giving appropriate credit. This is essential for maintaining ethical standards in both academic and professional contexts.

Additionally, I will use AI as a support tool for enhancing creativity rather than replacing it. By combining AI-generated suggestions with my own ideas, I can create more original and meaningful work.

Finally, I will remain aware of potential ethical risks, such as over-reliance or unintentional plagiarism, and take steps to avoid them. This includes reviewing outputs carefully and ensuring that all work aligns with principles of originality and fair use.