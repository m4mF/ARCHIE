// The keys in the game's "Mod Settings" menu. Without the mod Mod Settings this class does nothing.
// init.lua passes the values on, the core outside the game reads the keys itself.
// "Archie-Menu-..." are the texts in ArchieMenu.archive, English and German (archie-quests/menu_texts.py).
public class ArchieKeys extends ScriptableSystem {

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Keys")
  @runtimeProperty("ModSettings.category.order", "1")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Talk")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Talk-Info")
  public let archieTalk: EInputKey = EInputKey.IK_NumPad0;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Keys")
  @runtimeProperty("ModSettings.category.order", "1")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Stop")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Stop-Info")
  public let archieStop: EInputKey = EInputKey.IK_NumPeriod;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Keys")
  @runtimeProperty("ModSettings.category.order", "1")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Pause")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Pause-Info")
  public let archiePause: EInputKey = EInputKey.IK_Pause;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Keys")
  @runtimeProperty("ModSettings.category.order", "1")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Next")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Next-Info")
  public let archieNext: EInputKey = EInputKey.IK_NumPlus;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Keys")
  @runtimeProperty("ModSettings.category.order", "1")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Shard")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Shard-Info")
  public let archieShard: EInputKey = EInputKey.IK_NumMinus;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Keys")
  @runtimeProperty("ModSettings.category.order", "1")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-OpenList")
  @runtimeProperty("ModSettings.description", "Archie-Menu-OpenList-Info")
  public let archieChecklist: EInputKey = EInputKey.IK_NumStar;
}
