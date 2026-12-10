
Function Get-Annotate {
    [CmdletBinding()]
    Param(
        [ValidatePattern("^[\s*]*$")]
        [string[]]$Garden
    )

    # Handle gardens with no rows.
    $rows = $Garden.Count

    if ($rows -eq 0) {
        return
    }

    # Handle gardens with no columns.
    $cols = $Garden[0].Length

    if ($cols -eq 0) {
        return $Garden
    }

    # Convert rows into character arrays.
    $field = @(
        $Garden | ForEach-Object {
            ,$_.ToCharArray()
        }
    )

    # Create a separate grid for flower counts.
    $counts = [int[,]]::new($rows, $cols)

    # Visit every cell.
    for ($row = 0; $row -lt $rows; $row++) {
        for ($col = 0; $col -lt $cols; $col++) {

            # Process only flowers.
            if ($field[$row][$col] -ne "*") {
                continue
            }

            # Visit the eight surrounding positions.
            for ($rowOffset = -1; $rowOffset -le 1; $rowOffset++) {
                for ($colOffset = -1; $colOffset -le 1; $colOffset++) {

                    # Skip the flower's own position.
                    if ($rowOffset -eq 0 -and $colOffset -eq 0) {
                        continue
                    }

                    $neighborRow = $row + $rowOffset
                    $neighborCol = $col + $colOffset

                    # Ignore positions outside the garden.
                    if (
                        $neighborRow -lt 0 -or
                        $neighborRow -ge $rows -or
                        $neighborCol -lt 0 -or
                        $neighborCol -ge $cols
                    ) {
                        continue
                    }

                    # Increase the neighbouring cell's count.
                    $counts[$neighborRow, $neighborCol]++
                }
            }
        }
    }

    # Construct the final annotated garden.
    $result = [System.Collections.Generic.List[string]]::new()

    for ($row = 0; $row -lt $rows; $row++) {
        $annotatedRow = [char[]]$field[$row].Clone()

        for ($col = 0; $col -lt $cols; $col++) {

            if (
                $field[$row][$col] -eq " " -and
                $counts[$row, $col] -gt 0
            ) {
                $annotatedRow[$col] = [char]([string]$counts[$row, $col])
            }
        }

        $result.Add((-join $annotatedRow))
    }

    return $result.ToArray()
}
