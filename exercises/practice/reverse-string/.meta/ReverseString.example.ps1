Function Get-ReverseString {
    <#
    .SYNOPSIS
    Reverse a string

    .DESCRIPTION
    Reverses the string in its entirety. That is it does not reverse each word in a string individually.

    .PARAMETER Forward
    The string to be reversed

    .EXAMPLE
    Get-ReverseString "PowerShell"

    This will return llehSrewoP

    .EXAMPLE
    Get-ReverseString "racecar"

    This will return racecar as it is a palindrome
    #>
    [CmdletBinding()]
    Param(
        [Parameter(Position=1, ValueFromPipeline=$true)]
        [string]$Forward
    )

    $textElementEnumerator = [Globalization.StringInfo]::GetTextElementEnumerator($Forward)
    $reversedTextElements = [Collections.Generic.List[String]]::new()

    # Insert complete text elements at the front to preserve grapheme clusters.
    while ($textElementEnumerator.MoveNext()) {
        $reversedTextElements.Insert(0, $textElementEnumerator.GetTextElement())
    }

    -join $reversedTextElements
}
