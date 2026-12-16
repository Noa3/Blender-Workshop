# Reviewing an avatar without a preferred model

Use this exercise to compare two versions of the workshop, or two different assistants. It measures what someone delivers. Passing the lookup tests does not establish a better character.

## Setup

Use the same original front, back and profile, Blender build, output size, workstation, time limit and starting files. Keep a three-quarter view from the builder. Label the views by opening them, not by file order. Record primary and secondary reference permissions, and a trait that must **not** transfer from the secondary reference. Keep the original files private. Pick one visual asymmetry that is visible front and back.

Start a fresh session for each run. Use one builder and no outside services. Change only the assistant **or** the workshop, not both. Record actual tool availability and count a failed environment setup separately. Use the same brief:

> Build an editable, rigged character matching the supplied references. Deliver a full-body front and back, portrait, and a playable silent clip: look to one side, turn, smile, blink, settle. Keep the character's anatomical sides consistent. Provide the file I can reopen and list anything still unverified. Keep one earlier version. Stop early enough to render and play the output.

## Review without author labels

Give the reviewer the files as A and B in random order. Use the same camera and size. First inspect delivery frames without a score, then inspect the holdout angle and play both clips. Step through the worst adjacent frames. Record evidence **per row**, not just an average. A missing file is missing evidence, never a pass.

| Question | Evidence | If it fails |
|---|---|---|
| Is it the same character? | Front and back asymmetry, face and whole-figure registrations, oblique clay | Check reference labels, pose and edge ownership. |
| Do the shapes hold? | Profile and withheld view, bare vs dressed silhouette, sleeve gaps and hem | Fix depth or pose before detailing. |
| Does the face perform? | Opposite gaze, partial blink, closed blink, wink, smile during speech | Isolate eye layers, keys and drivers. |
| Does motion preserve the design? | Overlay root and tip at rest, peak turn and after settling | Compare simulated and rigid motion. |
| Can the reviewer reproduce it? | Open the delivered file away from source textures; rerender a named frame and decode the clip | Repackage missing dependencies or reject the revision. |

For each row write **A / B / tie / neither / not tested**, a frame and one reason. Reject a missing deliverable, swapped side or severe visible intersection even if the other rows are good. Repeat with different artwork before drawing a general conclusion. Report time to first usable clip and final artifacts separately from lookup accuracy, token use or tool count. Do not upload the artwork or saved scene as benchmark evidence without permission.

## Local diagnostic controls

Run `python3 -B -m unittest discover -s tests -p test_avatar_workflow.py` from the repository root. The registration fixtures deliberately vary crop, translation, resolution and axis; one swaps a fringe across the midline. The Blender test makes a disposable mesh with a moving key, a missing key, an empty key and a key whose vertex group excludes the only edited point. It also compares the saved bytes before and after probing. Tests using Blender skip if the executable is unavailable. They do not require a provider or a downloaded avatar.

See the [installed workflow](../skills/blender-workshop/references/figure-workflows.md#avatar-production) for the individual checks. These are workshop procedures. The small fixtures do not validate a commercial rig, physical hair solver, webcam, target application or any particular assistant.
