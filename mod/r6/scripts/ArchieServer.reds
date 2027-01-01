// "Virtual Insanity": the servers next to Judy's workshop are mere decoration, no device. While server.lua offers it, a choice
// drawn like one in a scene stands on the screen, and the usual key takes it. Nothing in the room is changed.
// It gives way to every real choice and prompt, also to those of other mods.

public class ArchieServer extends ScriptableSystem {
  private let m_dialogs: wref<dialogWidgetGameController>;
  private let m_player: wref<PlayerPuppet>;
  private let m_keys: ref<ArchieServerKeys>;
  private let m_offered: Bool;
  private let m_shown: Bool;
  private let m_transfer: ref<ArchieTransfer>;  // the connection bar is filling

  public final static func Get(gameInstance: GameInstance) -> ref<ArchieServer> {
    return GameInstance.GetScriptableSystemsContainer(gameInstance).Get(n"ArchieServer") as ArchieServer;
  }

  public final func SetDialogs(dialogs: wref<dialogWidgetGameController>) -> Void {
    this.m_dialogs = dialogs;
  }

  public final func IsOffered() -> Bool {
    return this.m_offered;
  }

  public final func SetShown(shown: Bool) -> Void {
    this.m_shown = shown;
  }

  // server.lua calls this when V steps up to the server or away from it
  public final func Offer(player: ref<PlayerPuppet>, offered: Bool) -> Void {
    if Equals(this.m_offered, offered) || offered && IsDefined(this.m_transfer) {
      return;
    }
    this.m_offered = offered;
    this.m_shown = false;
    if IsDefined(this.m_player) && IsDefined(this.m_keys) {
      this.m_player.UnregisterInputListener(this.m_keys);
    }
    this.m_player = null;
    if offered {
      this.m_keys = new ArchieServerKeys();
      this.m_keys.server = this;
      this.m_player = player;
      player.RegisterInputListener(this.m_keys, n"Choice1");
      player.RegisterInputListener(this.m_keys, n"ChoiceApply");
    }
    if IsDefined(this.m_dialogs) {
      this.m_dialogs.ArchieRefresh();
    }
  }

  public final func Take() -> Void {
    let player: ref<PlayerPuppet> = this.m_player;
    if !this.m_offered || !this.m_shown || !IsDefined(player) {
      return;
    }
    let gameInstance: GameInstance = this.GetGameInstance();
    this.Offer(player, false);
    GameInstance.GetAudioSystem(gameInstance).Play(n"ui_menu_onpress");
    GameObjectEffectHelper.StartEffectEvent(player, n"transition_glitch_loop", false);
    let over: ref<ArchieGlitchOver> = new ArchieGlitchOver();
    over.player = player;
    GameInstance.GetDelaySystem(gameInstance).DelayCallback(over, 0.8, false);
    this.m_transfer = new ArchieTransfer();
    this.m_transfer.server = this;
    this.m_transfer.Begin(gameInstance);
  }

  // Only now the fact is set: a save made while the bar fills offers the choice again. server.lua then starts the recording.
  public final func Connected() -> Void {
    this.m_transfer = null;
    SetFactValue(this.GetGameInstance(), n"archie_side_used", 1);
  }

  // Something solid within reach, at the height of a control panel: the cabinet, but neither the floor nor the empty aisle.
  public final func LooksAtCabinet(player: ref<PlayerPuppet>) -> Bool {
    let from: Vector4;
    let forward: Vector4;
    let hit: TraceResult;
    GameInstance.GetTargetingSystem(this.GetGameInstance()).GetDefaultCrosshairData(player, from, forward);
    if !GameInstance.GetSpatialQueriesSystem(this.GetGameInstance())
      .SyncRaycastByCollisionGroup(from, from + forward * 2.3, n"Static", hit, true, false) {
      return false;
    }
    let feet: Vector4 = player.GetWorldPosition();
    let height: Float = hit.position.Z - feet.Z;
    return height > 0.5 && height < 2.3;
  }

  public final func StandsInTheRain(player: ref<PlayerPuppet>) -> Bool {
    return NotEquals(GameInstance.GetWeatherSystem(this.GetGameInstance()).GetRainIntensityType(), worldRainIntensity.NoRain)
      && !IsEntityInInteriorArea(player) && !VehicleComponent.IsMountedToVehicle(this.GetGameInstance(), player);
  }
}

public class ArchieServerKeys extends IScriptable {
  public let server: wref<ArchieServer>;

  protected cb func OnAction(action: ListenerAction, consumer: ListenerActionConsumer) -> Bool {
    let type: gameinputActionType = ListenerAction.GetType(action);
    if IsDefined(this.server)
      && (Equals(type, gameinputActionType.BUTTON_PRESSED) || Equals(type, gameinputActionType.BUTTON_RELEASED)) {
      this.server.Take();
    }
  }
}

public class ArchieGlitchOver extends DelayCallback {
  public let player: wref<PlayerPuppet>;

  public func Call() -> Void {
    if IsDefined(this.player) {
      GameObjectEffectHelper.StopEffectEvent(this.player, n"transition_glitch_loop");
    }
  }
}

// The game's own connection bar (HUDProgressBarController), filled over its blackboard as the game itself does it.
// If the game is using the bar already, it stays untouched and only the time passes.
public class ArchieTransfer extends DelayCallback {
  public let server: wref<ArchieServer>;
  private let m_game: GameInstance;
  private let m_bar: wref<IBlackboard>;
  private let m_step: Int32;

  private final static func Steps() -> Int32 = 100;
  private final static func Hold() -> Int32 = 8;     // full, before it closes
  private final static func Cleanup() -> Int32 = 60; // the closing animation is over

  public final func Begin(gameInstance: GameInstance) -> Void {
    let def: ref<UI_HUDProgressBarDef> = GetAllBlackboardDefs().UI_HUDProgressBar;
    let bar: ref<IBlackboard> = GameInstance.GetBlackboardSystem(gameInstance).Get(def);
    this.m_game = gameInstance;
    if IsDefined(bar) && !bar.GetBool(def.Active) {
      this.m_bar = bar;
      bar.SetFloat(def.ProgressBump, 0.0, true);
      bar.SetFloat(def.Progress, 0.0, true);
      bar.SetString(def.Header, ArchieTexts.Get(n"archie_quests_ui_connecting", "Connecting server to A.R.C.H.I.E."), true);
      bar.SetString(def.BottomText, ArchieTexts.Get(n"archie_quests_ui_routing", "Routing test recording"), true);
      bar.SetString(def.CompletedText, ArchieTexts.Get(n"archie_quests_ui_connected", "Connection established"), true);
      bar.SetVariant(def.MessageType, ToVariant(SimpleMessageType.Connection), true);
      bar.SetBool(def.Active, true, true);
    }
    this.Next();
  }

  private final func Next() -> Void {
    GameInstance.GetDelaySystem(this.m_game).DelayCallback(this, 0.05, false);
  }

  public func Call() -> Void {
    let def: ref<UI_HUDProgressBarDef> = GetAllBlackboardDefs().UI_HUDProgressBar;
    let steps: Int32 = ArchieTransfer.Steps();
    if !IsDefined(this.server) {
      return;
    }
    this.m_step += 1;
    if IsDefined(this.m_bar) && this.m_step <= steps {
      this.m_bar.SetFloat(def.Progress, this.m_step == steps ? 1.0 : Cast<Float>(this.m_step) / Cast<Float>(steps));
    }
    if this.m_step == steps + ArchieTransfer.Hold() {
      if IsDefined(this.m_bar) {
        this.m_bar.SetBool(def.Active, false, true);
      }
      this.server.Connected();
    }
    if this.m_step < steps + ArchieTransfer.Hold() + ArchieTransfer.Cleanup() {
      this.Next();
      return;
    }
    if IsDefined(this.m_bar) && !this.m_bar.GetBool(def.Active) {  // no words of ours for the next one
      this.m_bar.SetString(def.CompletedText, "LocKey#15455");
      this.m_bar.SetVariant(def.MessageType, ToVariant(SimpleMessageType.Undefined), true);
    }
  }
}

@addMethod(dialogWidgetGameController)
public final func ArchieRefresh() -> Void {
  this.OnInteractionsChanged();
}

@wrapMethod(dialogWidgetGameController)
protected cb func OnInitialize() -> Bool {
  let result: Bool = wrappedMethod();
  let owner: ref<GameObject> = this.GetPlayerControlledObject();
  if IsDefined(owner) {
    let server: ref<ArchieServer> = ArchieServer.Get(owner.GetGame());
    if IsDefined(server) {
      server.SetDialogs(this);
    }
  }
  return result;
}

// As in ArchieDataTerm.reds: one more list in the widget's own data while it is drawn, nothing on the blackboard.
@wrapMethod(dialogWidgetGameController)
protected func OnInteractionsChanged() -> Void {
  let owner: ref<GameObject> = this.GetPlayerControlledObject();
  let server: ref<ArchieServer>;
  if IsDefined(owner) {
    server = ArchieServer.Get(owner.GetGame());
  }
  if IsDefined(server) {
    server.SetDialogs(this);
  }
  if !IsDefined(server) || !server.IsOffered() {
    wrappedMethod();
    return;
  }
  if ArraySize(this.m_data.choiceHubs) > 0 || this.m_AreInteractionsOpen || this.m_IsLootingOpen {
    server.SetShown(false);
    wrappedMethod();
    return;
  }
  let choice: ListChoiceData;
  choice.localizedName = ArchieTexts.Get(n"archie_quests_ui_look", "Let A.R.C.H.I.E. take a look");
  let icon: wref<ChoiceCaptionIconPart_Record> = TweakDBInterface.GetChoiceCaptionIconPartRecord(t"ChoiceCaptionParts.UseIcon");
  if IsDefined(icon) {
    InteractionChoiceCaption.AddPartFromRecord(choice.captionParts, icon);
  }
  let hub: ListChoiceHubData;
  hub.id = 20770131;
  hub.activityState = EVisualizerActivityState.Active;
  hub.title = ArchieTexts.Get(n"archie_quests_ui_server", "Server");
  ArrayPush(hub.choices, choice);

  let activeHubID: Int32 = this.m_activeHubID;
  let selectedIndex: Int32 = this.m_selectedIndex;
  let dialogsOpen: Bool = this.m_AreDialogsOpen;
  ArrayPush(this.m_data.choiceHubs, hub);
  this.m_activeHubID = hub.id;
  this.m_selectedIndex = 0;
  this.m_AreDialogsOpen = true;
  wrappedMethod();
  ArrayClear(this.m_data.choiceHubs);
  this.m_activeHubID = activeHubID;
  this.m_selectedIndex = selectedIndex;
  this.m_AreDialogsOpen = dialogsOpen;
  server.SetShown(true);
}
