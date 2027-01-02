// Volume, comments and progress in the game's "Mod Settings" menu. Without the mod Mod Settings this does nothing.
// init.lua passes the values on, menu_settings.py of the core knows the same names, levels and defaults.
// "Archie-Menu-..." are the texts in ArchieMenu.archive, English and German (archie-quests/menu_texts.py).
// Mod Settings remembers a choice by the name of the variable: a renamed one starts again with its default.
enum ArchieLevel {
  Off = 0,
  Rare = 1,
  Normal = 2,
  Always = 3
}

// The order is also known to menu_settings.py (COMPLETIONIST) and init.lua.
enum ArchieCompletionist {
  Off = 0,
  Together = 1,
  Only = 2
}

enum ArchieChecklist {
  Off = 0,
  Key = 1
}

public class ArchieSettings extends ScriptableSystem {

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Voice")
  @runtimeProperty("ModSettings.category.order", "2")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Volume")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Volume-Info")
  @runtimeProperty("ModSettings.step", "5")
  @runtimeProperty("ModSettings.min", "0")
  @runtimeProperty("ModSettings.max", "150")
  public let archie_volume: Int32 = 100;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Completionist")
  @runtimeProperty("ModSettings.category.order", "5")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Route")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Route-Info")
  @runtimeProperty("ModSettings.displayValues.Off", "Archie-Menu-Off")
  @runtimeProperty("ModSettings.displayValues.Together", "Archie-Menu-Together")
  @runtimeProperty("ModSettings.displayValues.Only", "Archie-Menu-Only")
  public let archie_completionist: ArchieCompletionist = ArchieCompletionist.Off;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Completionist")
  @runtimeProperty("ModSettings.category.order", "5")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-List")
  @runtimeProperty("ModSettings.description", "Archie-Menu-List-Info")
  @runtimeProperty("ModSettings.displayValues.Off", "Archie-Menu-Off")
  @runtimeProperty("ModSettings.displayValues.Key", "Archie-Menu-ByKey")
  public let archie_checklist: ArchieChecklist = ArchieChecklist.Off;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Enabled")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Enabled-Info")
  public let archie_enabled: Bool = true;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Gap")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Gap-Info")
  @runtimeProperty("ModSettings.step", "5")
  @runtimeProperty("ModSettings.min", "0")
  @runtimeProperty("ModSettings.max", "300")
  public let archie_min_gap_s: Int32 = 15;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Health")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Health-Info")
  @runtimeProperty("ModSettings.displayValues.Off", "Archie-Menu-Off")
  @runtimeProperty("ModSettings.displayValues.Rare", "Archie-Menu-Rare")
  @runtimeProperty("ModSettings.displayValues.Normal", "Archie-Menu-Normal")
  @runtimeProperty("ModSettings.displayValues.Always", "Archie-Menu-Always")
  public let archie_level_health: ArchieLevel = ArchieLevel.Normal;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Fights")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Fights-Info")
  @runtimeProperty("ModSettings.displayValues.Off", "Archie-Menu-Off")
  @runtimeProperty("ModSettings.displayValues.Rare", "Archie-Menu-Rare")
  @runtimeProperty("ModSettings.displayValues.Normal", "Archie-Menu-Normal")
  @runtimeProperty("ModSettings.displayValues.Always", "Archie-Menu-Always")
  public let archie_level_fights: ArchieLevel = ArchieLevel.Normal;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Jobs")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Jobs-Info")
  @runtimeProperty("ModSettings.displayValues.Off", "Archie-Menu-Off")
  @runtimeProperty("ModSettings.displayValues.Rare", "Archie-Menu-Rare")
  @runtimeProperty("ModSettings.displayValues.Normal", "Archie-Menu-Normal")
  @runtimeProperty("ModSettings.displayValues.Always", "Archie-Menu-Always")
  public let archie_level_jobs: ArchieLevel = ArchieLevel.Always;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Finds")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Finds-Info")
  @runtimeProperty("ModSettings.displayValues.Off", "Archie-Menu-Off")
  @runtimeProperty("ModSettings.displayValues.Rare", "Archie-Menu-Rare")
  @runtimeProperty("ModSettings.displayValues.Normal", "Archie-Menu-Normal")
  @runtimeProperty("ModSettings.displayValues.Always", "Archie-Menu-Always")
  public let archie_level_finds: ArchieLevel = ArchieLevel.Always;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Districts")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Districts-Info")
  public let archie_district: Bool = true;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Vehicles")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Vehicles-Info")
  public let archie_vehicle: Bool = true;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Words")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Words-Info")
  public let archie_mind_words: Bool = true;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Comments")
  @runtimeProperty("ModSettings.category.order", "3")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Johnny")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Johnny-Info")
  public let archie_johnny: Bool = true;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Unlock")
  @runtimeProperty("ModSettings.category.order", "4")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Story")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Story-Info")
  public let archie_story_progress: Bool = false;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Unlock")
  @runtimeProperty("ModSettings.category.order", "4")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Tech")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Tech-Info")
  public let archie_tech_progress: Bool = false;

  @runtimeProperty("ModSettings.mod", "A.R.C.H.I.E.")
  @runtimeProperty("ModSettings.category", "Archie-Menu-Unlock")
  @runtimeProperty("ModSettings.category.order", "4")
  @runtimeProperty("ModSettings.displayName", "Archie-Menu-Memories")
  @runtimeProperty("ModSettings.description", "Archie-Menu-Memories-Info")
  public let archie_memories: Bool = false;
}
