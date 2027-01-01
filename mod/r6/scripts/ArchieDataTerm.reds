// "The Sound of Silence": while its objective asks for a DataTerm, every DataTerm offers "Sync city data".
// It stands where "Select destination" is otherwise, on the same key, and works with fast travel switched off as well.
// Once it is used, or without the objective, a DataTerm is what it was. init.lua observes DataTerm.ArchieOnSynced.

public class ArchieSyncCityData extends ActionBool {

  public final func SetProperties() -> Void {
    this.actionName = n"ArchieSyncCityData";
    this.prop = DeviceActionPropertyFunctions.SetUpProperty_Bool(this.actionName, true, this.actionName, this.actionName);
  }

  // The record of the vanilla choice brings the key, the caption comes from interactionItemLogicController below.
  public func GetTweakDBChoiceRecord() -> String {
    return "SellectDestination";
  }

  public func CompleteAction(gameInstance: GameInstance) -> Void {
    if !ArchieSyncCityData.IsWanted(gameInstance) {
      return;
    }
    SetFactValue(gameInstance, n"archie_synced", 1);
    let terminal: ref<DataTerm> = GameInstance.FindEntityByID(gameInstance, this.GetRequesterID()) as DataTerm;
    if IsDefined(terminal) {
      terminal.ArchieOnSynced();
    }
  }

  public final static func Caption() -> String {
    return ArchieTexts.Get(n"archie_quests_ui_sync_plain", "[A.R.C.H.I.E.] Sync city data");
  }

  public final static func IsIn(choices: array<InteractionChoiceData>) -> Bool {
    for choice in choices {
      if ArraySize(choice.data) > 0 {
        let action: ref<DeviceAction> = FromVariant<ref<DeviceAction>>(choice.data[0]);
        if IsDefined(action as ArchieSyncCityData) {
          return true;
        }
      }
    }
    return false;
  }

  public final static func IsWanted(gameInstance: GameInstance) -> Bool {
    if GetFact(gameInstance, n"archie_synced") != 0 {
      return false;
    }
    let journal: ref<JournalManager> = GameInstance.GetJournalManager(gameInstance);
    let objective: wref<JournalEntry> = journal.GetEntryByString(
      "quests/minor_quest/archie_00_sound_of_silence/main/obj_update", "gameJournalQuestObjective");
    return IsDefined(objective) && Equals(journal.GetEntryState(objective), gameJournalEntryState.Active);
  }
}

@wrapMethod(DataTermControllerPS)
public func GetActions(out actions: array<ref<DeviceAction>>, context: GetActionsContext) -> Bool {
  if !wrappedMethod(actions, context) {
    return false;
  }
  if Equals(this.GetFastravelTriggerType(), EFastTravelTriggerType.Manual)
    && NotEquals(this.GetFastravelDeviceType(), EFastTravelDeviceType.SubwayGate)
    && ArchieSyncCityData.IsWanted(this.GetGameInstance()) {
    let i: Int32 = ArraySize(actions) - 1;
    while i >= 0 {
      if IsDefined(actions[i] as OpenWorldMapDeviceAction) {
        ArrayErase(actions, i);
      }
      i -= 1;
    }
    let sync: ref<ArchieSyncCityData> = new ArchieSyncCityData();
    sync.SetUp(this);
    sync.SetProperties();
    sync.AddDeviceName(this.m_deviceName);
    sync.CreateInteraction();
    ArrayPush(actions, sync);
  }
  return true;
}

// The screen flickers, and the choice makes room for the usual one.
@addMethod(DataTerm)
public final func ArchieOnSynced() -> Void {
  this.StartShortGlitch();
  this.DetermineInteractionStateByTask();
}

@wrapMethod(interactionItemLogicController)
private final func SetLabel(data: script_ref<InteractionChoiceData>, isItemBroken: Bool) -> Void {
  wrappedMethod(data, isItemBroken);
  if ArchieSyncCityData.IsIn([Deref(data)]) {
    inkTextRef.SetText(this.m_label, ArchieSyncCityData.Caption());
    inkTextRef.SetText(this.m_labelFail, ArchieSyncCityData.Caption());
  }
}

// The choice is drawn like one in a scene: "DATATERM", the key, and the filled bar with the hand. The key itself stays with
// the DataTerm. Only the drawing changes: the widget of the dialogs shows one more list while the choice is offered, and the
// plain prompt hides. During a real dialog the plain prompt, with the caption above, is what there is.
@addField(dialogWidgetGameController)
private let m_archieOffered: Bool;

@addMethod(dialogWidgetGameController)
public final func ArchieOffer(offered: Bool) -> Void {
  this.m_archieOffered = offered;
}

@wrapMethod(InteractionUIBase)
protected func UpdateInteractionData(const data: script_ref<InteractionChoiceHubData>) -> Void {
  let dialogs: ref<dialogWidgetGameController> = this as dialogWidgetGameController;
  if IsDefined(dialogs) {
    let hub: InteractionChoiceHubData = Deref(data);
    dialogs.ArchieOffer(hub.active && ArchieSyncCityData.IsIn(hub.choices));
  }
  wrappedMethod(data);
}

@wrapMethod(dialogWidgetGameController)
protected func OnInteractionsChanged() -> Void {
  if !this.m_archieOffered || ArraySize(this.m_data.choiceHubs) > 0 {
    wrappedMethod();
    return;
  }
  let choice: ListChoiceData;
  choice.localizedName = ArchieTexts.Get(n"archie_quests_ui_sync", "Sync city data");
  let icon: wref<ChoiceCaptionIconPart_Record> = TweakDBInterface.GetChoiceCaptionIconPartRecord(t"ChoiceCaptionParts.UseIcon");
  if IsDefined(icon) {
    InteractionChoiceCaption.AddPartFromRecord(choice.captionParts, icon);
  }
  let hub: ListChoiceHubData;
  hub.id = 20770129;
  hub.activityState = EVisualizerActivityState.Active;
  hub.title = ArchieTexts.Get(n"archie_quests_ui_dataterm", "DataTerm");
  ArrayPush(hub.choices, choice);

  let activeHubID: Int32 = this.m_activeHubID;
  let selectedIndex: Int32 = this.m_selectedIndex;
  let dialogsOpen: Bool = this.m_AreDialogsOpen;
  let interactionsOpen: Bool = this.m_AreInteractionsOpen;
  ArrayPush(this.m_data.choiceHubs, hub);
  this.m_activeHubID = hub.id;
  this.m_selectedIndex = 0;
  this.m_AreDialogsOpen = true;
  this.m_AreInteractionsOpen = false;  // no arrow to the prompt that is hidden
  wrappedMethod();
  ArrayClear(this.m_data.choiceHubs);
  this.m_activeHubID = activeHubID;
  this.m_selectedIndex = selectedIndex;
  this.m_AreDialogsOpen = dialogsOpen;
  this.m_AreInteractionsOpen = interactionsOpen;
}

@wrapMethod(interactionWidgetGameController)
private final func ResolveRootVisibility() -> Void {
  wrappedMethod();
  if this.m_dataActive && ArchieSyncCityData.IsIn(this.m_currentOptions) {
    let defs: ref<UIInteractionsDef> = GetAllBlackboardDefs().UIInteractions;
    let dialogs: DialogChoiceHubs = FromVariant<DialogChoiceHubs>(this.m_bbInteraction.GetVariant(defs.DialogChoiceHubs));
    if ArraySize(dialogs.choiceHubs) == 0 {
      this.m_root.SetVisible(false);
    }
  }
}
