
# Hints

## Choosing an implementation approach

There are two useful ways to think about annotating a Flower Field garden.

### 1. Start with each empty cell

Represent the garden as a grid of characters.

- Visit every cell in the garden.
- If the cell is empty, inspect its eight surrounding positions.
- Count the neighbouring flowers.
- Replace the empty cell with the count if at least one flower is nearby.

This approach is straightforward because each empty cell calculates its own answer.

**Trade-off:** You repeatedly inspect neighbouring positions for each empty cell. You do not need a separate grid to store the counts.

### 2. Start with each flower

Instead of asking every empty cell how many flowers surround it, let each flower contribute to the counts of its neighbours.

- Create a separate grid of integer counts, initially set to zero.
- Visit every flower in the garden.
- Increase the count of each valid neighbouring position.
- After processing all flowers, use the count grid to annotate the empty cells.

This approach separates the original garden from the calculated counts.

**Trade-off:** You need additional memory for the count grid, but you accumulate counts directly around flowers rather than repeatedly counting them from each empty cell.

### Small worked example

Consider this garden:

```text
*·
··
```

Here, `·` represents an empty space for display purposes.

The flower is adjacent to all three empty cells. Therefore, each empty cell receives a count of one.

Result:

```text
*1
11
```

### Comparing the approaches

Both approaches examine a fixed maximum of eight neighbouring positions per cell, so both have O(rows × columns) time complexity.

The main difference is how they calculate the counts:

- **Empty-cell-first:** Each empty cell looks around itself.
- **Flower-first:** Each flower updates the counts of the cells around it.

Choose the representation and approach that make the neighbour calculations easiest to understand and maintain.
