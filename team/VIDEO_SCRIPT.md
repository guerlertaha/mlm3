# Video script, about 2 min (challenge 3.11)

| time | show | say |
|---|---|---|
| 0:00–0:15 | Title slide: "Automated zone-axis alignment, challenge 3.11", team names | "We built a fully autonomous program that finds a nanoparticle in a digital-twin TEM, tilts it onto a zone axis and takes a high-resolution image, with no human in the loop." |
| 0:15–0:40 | Pipeline diagram (the 5 steps in `SUMMARY.md`) or the table in `README_solution.md` | "For every specimen: we set the height with a focus wobbler, search for the object with a detector for each specimen type, and zoom in through four magnifications while keeping it centred. Then we switch to nano-beam diffraction, estimate the crystal orientation and drive the stage to the nearest zone axis. Finally we focus to Scherzer and save the image." |
| 0:40–1:05 | FeOx run from `zone_axis_runs_final/`: overview image, then diffraction pattern, then HRTEM frame | "This is our best final result, the iron-oxide core–shell particle. The orientation fit found the hematite zone and ended 1.6 milliradians off the axis, for a score of 0.56. In development, gold reached 0.72 and MgO cubes 0.45." |
| 1:05–1:20 | Results table in `SUMMARY.md` | "In the final run all eight specimens ran to the end without a crash, for a total of 0.07. Most losses came before diffraction: tracking the object across magnifications on busy supports." |
| 1:20–1:45 | Log or plot of the MgO bias test (`team/results/pc2_bias_lacey2027.log`) | "The biggest lesson was about MgO. Our intensity-based tilt estimate returned 20 to 85 milliradians whatever the true tilt was. Far from the zone, the spots simply don't fix the tilt. And a high fit score didn't mean a correct orientation." |
| 1:45–2:00 | List of next steps | "Next, we'd use a joint multi-tilt fit for the coarse approach, a fit score that counts both precision and recall, and better stage calibration. Thanks for watching." |

Tip: a screen recording of the repo, the run images and the summary is enough. Make the text large enough to read.
