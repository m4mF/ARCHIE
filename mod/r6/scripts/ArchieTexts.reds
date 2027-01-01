// What the scripts write on the screen, in the language of the interface. The texts are in ARCHIE.archive, see texts.py and
// texts_de.py. Without ArchiveXL, or in a language that has none, it is English.
public abstract class ArchieTexts {
  public final static func Get(key: CName, english: String) -> String {
    let text: String = GetLocalizedTextByKey(key);
    return StrLen(text) == 0 || Equals(text, NameToString(key)) ? english : text;
  }
}
