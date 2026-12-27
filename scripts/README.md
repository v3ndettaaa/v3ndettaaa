# Light up your own skyline

![Pixel city with windows lit by GitHub contributions](../assets/skyline.svg)

Read the city from left to right, one week per column. Sunday is the top floor and Saturday is the bottom. Dark windows are quiet days. The four shades of light match the four activity levels on GitHub’s contribution calendar.

## Add it to your profile

1. Copy [the city](../assets/skyline.svg), [the Python script](./skyline.py) and [the workflow](../.github/workflows/skyline.yml) into the same paths in your profile repository.
2. Add this line to your profile README:

   ```html
   <img src="./assets/skyline.svg" width="100%" alt="My year on GitHub. Brighter windows mark days with more contributions.">
   ```

3. Once the files are on your default branch, go to **Actions → Light the skyline → Run workflow**. The first run replaces my lights with yours.

The workflow reads the repository owner’s calendar using GitHub’s built-in token. It checks daily at 01:17 UTC and commits `assets/skyline.svg` only when the lights change. Your repository must allow GitHub Actions to push to the default branch.

To change the window colors, edit `LIGHTS` in [skyline.py](./skyline.py). To preview locally with an authenticated [GitHub CLI](https://cli.github.com/), run `GITHUB_REPOSITORY_OWNER=your-username python3 scripts/skyline.py` from the repository root. A local login may see private activity, so check the result before publishing it.
