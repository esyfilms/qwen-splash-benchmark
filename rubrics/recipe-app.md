# Recipe app: functional checks from the brief

These are the acceptance checks, not a completed ranking.

1. In a clean browser, browse the supplied recipes; search and use the saved-only filter.
2. Save and unsave a recipe and check state on reload.
3. Create or edit a recipe, including servings, ingredient quantities and ordered steps; exercise serving scaling.
4. Copy the model's share JSON and import it in a clean profile. Check that the recipe data survives the round trip.
5. Apply the revision at the same URL and check that saved recipes and user-created recipes remain present.
6. Enter cooking mode, check that only the current step is visible, verify progress and boundary controls, and leave cooking mode without losing state.
7. Test at mobile and desktop widths. Label missed or unverified steps explicitly; a completed HTML file is not a functional pass.
