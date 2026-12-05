[CmdletBinding()]
param([string]$Wav)

# PowerShell Windows 5.1 fournit System.Speech via .NET Framework.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$engine = $null
try {
    Add-Type -AssemblyName System.Speech
    $info = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() |
        Where-Object { $_.Culture.Name -eq 'fr-FR' } | Select-Object -First 1
    if (-not $info) { throw 'Installe la reconnaissance vocale du francais (France) dans les langues de Windows.' }
    $engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new($info)

    # Construire le e accentue aussi sous Windows PowerShell 5.1.
    $reveil = 'r' + [char]0xE9 + 'veille-toi'
    $dodo = @('dodo', 'fais dodo', 'fait dodo')
    $choices = [System.Speech.Recognition.Choices]::new([string[]]@('oui', 'dis oui', 'non', 'dodo', 'fais dodo', $reveil))
    $builder = [System.Speech.Recognition.GrammarBuilder]::new()
    $builder.Culture = $info.Culture
    $builder.Append($choices)
    $engine.LoadGrammar([System.Speech.Recognition.Grammar]::new($builder))
    $engine.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    $engine.EndSilenceTimeout = [TimeSpan]::FromMilliseconds(300)
    $engine.EndSilenceTimeoutAmbiguous = [TimeSpan]::FromMilliseconds(500)
    if ($Wav) {
        $engine.SetInputToWaveFile($Wav)
    } else {
        $engine.SetInputToDefaultAudioDevice()
    }
    [Console]::WriteLine('PRET')
    do {
        $result = $engine.Recognize([TimeSpan]::FromSeconds(5))
        if ($null -eq $result) {
            if ($Wav) { break }
            continue
        }
        $phrase = ($result.Text.Trim().TrimEnd('.', '!', '?') -replace '[- ]+', ' ')
        if ($result.Confidence -ge 0.60) {
            if ($dodo -contains $phrase) { [Console]::WriteLine('DODO'); continue }
            if ($phrase -ieq ($reveil -replace '-', ' ')) { [Console]::WriteLine('REVEIL'); continue }
        }
        # En dictee continue un « oui » non accentue peut avoir un score individuel nul.
        $phraseReconnue = $result.Words.Count -gt 1 -and $result.Confidence -ge 0.30
        foreach ($word in $result.Words) {
            if ($Wav) { Write-Verbose ("{0} ({1:N2})" -f $word.LexicalForm, $word.Confidence) }
            if ($word.LexicalForm -ieq 'oui' -and ($word.Confidence -ge 0.60 -or $phraseReconnue)) {
                [Console]::WriteLine('OUI')
                break
            }
        }
    } while (-not $Wav)
} catch {
    [Console]::Error.WriteLine($_.Exception.GetBaseException().Message)
    exit 1
} finally {
    if ($engine) { $engine.Dispose() }
}
