// The error where V wakes up at the landfill, in a red window like the one the game shows in The Rescue: same place, size,
// typeface, red, opening and closing. It is made of plain boxes and text; the Arasaka lettering comes from the game's own
// files. glitch.lua calls all of this and keeps the time. Nothing is saved.

public class ArchieWindow extends IScriptable {
  private let m_outer: ref<inkCanvas>;  // never scaled, it shows how large a unit is on the screen here
  private let m_sheet: ref<inkCanvas>;  // in units of a picture 2160 high
  private let m_bar: ref<inkRectangle>;
  private let m_back: ref<inkRectangle>;
  private let m_head: ref<inkRectangle>;
  private let m_frame: array<ref<inkRectangle>>;  // top, under the title, bottom, right
  private let m_band: array<ref<inkRectangle>>;  // the red field, its cut corner is made of steps
  private let m_rule: ref<inkRectangle>;
  private let m_box: ref<inkRectangle>;
  private let m_boxFrame: array<ref<inkRectangle>>;
  private let m_mark: ref<inkImage>;
  private let m_title: ref<inkText>;
  private let m_small: array<ref<inkText>>;
  private let m_lines: array<ref<inkText>>;
  private let m_logo: ref<inkImage>;
  private let m_words: array<String>;
  private let m_placed: Bool;

  public final static func Colour(red: Float, green: Float, blue: Float) -> HDRColor {
    let colour: HDRColor;
    colour.Red = red;
    colour.Green = green;
    colour.Blue = blue;
    colour.Alpha = 1.0;
    return colour;
  }

  public final static func Red() -> HDRColor {
    return ArchieWindow.Colour(1.1761, 0.3809, 0.3476);  // MainColors.Red
  }

  public final static func Dark() -> HDRColor {
    return ArchieWindow.Colour(0.2, 0.0, 0.0);
  }

  private final static func Both(value: Float) -> Vector2 {
    let pair: Vector2;
    pair.X = value;
    pair.Y = value;
    return pair;
  }

  // lines: seven, the last one stands alone
  public final static func Open(parent: ref<inkCompoundWidget>, title: String, lines: array<String>) -> ref<ArchieWindow> {
    if !IsDefined(parent) || ArraySize(lines) != 7 {
      return null;
    }
    let window: ref<ArchieWindow> = new ArchieWindow();
    window.Build(parent, title, lines);
    return window;
  }

  private final func Rectangle(x: Float, y: Float, width: Float, height: Float, color: HDRColor, opacity: Float) -> ref<inkRectangle> {
    let made: ref<inkRectangle> = new inkRectangle();
    made.SetAnchor(inkEAnchor.TopLeft);
    made.SetMargin(x, y, 0.0, 0.0);
    made.SetSize(width, height);
    made.SetTintColor(color);
    made.SetOpacity(opacity);
    made.Reparent(this.m_sheet);
    return made;
  }

  // y: the middle of the line. pivot: 0 = x is the left end, 0.5 = its middle
  private final func Text(text: String, x: Float, y: Float, size: Int32, style: CName, color: HDRColor, pivot: Float) -> ref<inkText> {
    let made: ref<inkText> = new inkText();
    made.SetFontFamily("base\\gameplay\\gui\\fonts\\raj\\raj.inkfontfamily");
    made.SetFontStyle(style);
    made.SetFontSize(size);
    made.SetLetterCase(textLetterCase.OriginalCase);
    made.SetText(text);
    made.SetFitToContent(true);
    made.SetAnchor(inkEAnchor.TopLeft);
    made.SetAnchorPoint(pivot, 0.5);
    made.SetMargin(x, y, 0.0, 0.0);
    made.SetTintColor(color);
    made.Reparent(this.m_sheet);
    return made;
  }

  private final func Picture(atlas: ResRef, part: CName, width: Float, height: Float) -> ref<inkImage> {
    let made: ref<inkImage> = new inkImage();
    made.SetAtlasResource(atlas);
    made.SetTexturePart(part);
    made.SetAnchor(inkEAnchor.TopLeft);
    made.SetSize(width, height);
    made.Reparent(this.m_sheet);
    return made;
  }

  private final func Build(parent: ref<inkCompoundWidget>, title: String, lines: array<String>) -> Void {
    let red: HDRColor = ArchieWindow.Red();
    let dark: HDRColor = ArchieWindow.Dark();
    this.m_words = lines;
    this.m_outer = new inkCanvas();
    this.m_outer.SetName(n"archie_window");
    this.m_outer.SetAnchor(inkEAnchor.TopLeft);
    this.m_outer.SetSize(3840.0, 2160.0);
    this.m_outer.SetInteractive(false);
    this.m_sheet = new inkCanvas();
    this.m_sheet.SetAnchor(inkEAnchor.TopLeft);
    this.m_sheet.SetSize(1320.0, 780.0);
    this.m_sheet.SetRenderTransformPivot(0.0, 0.0);
    this.m_sheet.SetVisible(false);
    this.m_sheet.Reparent(this.m_outer);

    this.m_back = this.Rectangle(152.0, 140.0, 976.0, 513.0, ArchieWindow.Colour(0.06, 0.03, 0.06), 0.5);
    this.m_head = this.Rectangle(152.0, 140.0, 976.0, 64.0, ArchieWindow.Colour(0.36, 0.0, 0.0), 0.6);
    ArrayPush(this.m_band, this.Rectangle(172.0, 222.0, 950.0, 100.0, red, 1.0));
    let step: Int32 = 0;
    while step < 12 {
      ArrayPush(this.m_band, this.Rectangle(172.0, 322.0 + 4.0 * Cast<Float>(step), 948.0 - 4.0 * Cast<Float>(step), 4.0, red, 1.0));
      step += 1;
    }
    this.m_rule = this.Rectangle(172.0, 295.0, 950.0, 2.0, dark, 0.6);
    this.m_bar = this.Rectangle(92.0, 140.0, 56.0, 513.0, red, 0.82);
    ArrayPush(this.m_frame, this.Rectangle(152.0, 139.0, 976.0, 3.0, red, 1.0));
    ArrayPush(this.m_frame, this.Rectangle(152.0, 203.0, 976.0, 3.0, red, 1.0));
    ArrayPush(this.m_frame, this.Rectangle(152.0, 651.0, 976.0, 3.0, red, 1.0));
    ArrayPush(this.m_frame, this.Rectangle(1126.0, 139.0, 3.0, 515.0, red, 1.0));
    this.Rectangle(152.0, 139.0, 3.0, 515.0, red, 1.0);

    this.m_mark = this.Picture(r"base\\gameplay\\gui\\quests\\assets\\q001_sandra.inkatlas", n"Attention_Logo", 27.0, 27.0);
    this.m_mark.SetMargin(243.0, 160.0, 0.0, 0.0);
    this.m_mark.SetTintColor(red);
    this.m_title = this.Text(title, 288.0, 173.0, 40, n"Medium", red, 0.0);
    this.m_title.SetTracking(2);
    ArrayPush(this.m_small, this.Text("NEURAL-IF", 183.0, 234.0, 15, n"Semi-Bold", dark, 0.0));
    ArrayPush(this.m_small, this.Text("RELIC_2", 288.0, 234.0, 15, n"Semi-Bold", dark, 0.0));
    ArrayPush(this.m_small, this.Text("BUS", 183.0, 249.5, 15, n"Semi-Bold", dark, 0.0));
    ArrayPush(this.m_small, this.Text("04.17", 288.0, 249.5, 15, n"Semi-Bold", dark, 0.0));
    ArrayPush(this.m_small, this.Text("PROC", 183.0, 265.0, 15, n"Semi-Bold", dark, 0.0));
    ArrayPush(this.m_small, this.Text("0017AE", 288.0, 265.0, 15, n"Semi-Bold", dark, 0.0));
    ArrayPush(this.m_small, this.Text("STATUS", 183.0, 280.5, 15, n"Semi-Bold", dark, 0.0));
    ArrayPush(this.m_small, this.Text("0x1F", 288.0, 280.5, 15, n"Semi-Bold", dark, 0.0));

    this.m_box = this.Rectangle(209.0, 432.0, 380.0, 42.0, red, 1.0);
    ArrayPush(this.m_boxFrame, this.Rectangle(209.0, 432.0, 380.0, 2.0, red, 1.0));
    ArrayPush(this.m_boxFrame, this.Rectangle(209.0, 472.0, 380.0, 2.0, red, 1.0));
    ArrayPush(this.m_boxFrame, this.Rectangle(209.0, 432.0, 2.0, 42.0, red, 1.0));
    ArrayPush(this.m_boxFrame, this.Rectangle(587.0, 432.0, 2.0, 42.0, red, 1.0));
    ArrayPush(this.m_lines, this.Text(lines[0], 196.0, 334.0, 38, n"Medium", dark, 0.0));
    ArrayPush(this.m_lines, this.Text(lines[1], 209.0, 408.0, 30, n"Semi-Bold", red, 0.0));
    ArrayPush(this.m_lines, this.Text(lines[2], 225.0, 453.0, 30, n"Semi-Bold", red, 0.0));
    ArrayPush(this.m_lines, this.Text(lines[3], 209.0, 516.0, 35, n"Semi-Bold", red, 0.0));
    ArrayPush(this.m_lines, this.Text(lines[4], 209.0, 564.0, 35, n"Semi-Bold", red, 0.0));
    ArrayPush(this.m_lines, this.Text(lines[5], 209.0, 612.0, 35, n"Semi-Bold", red, 0.0));
    ArrayPush(this.m_lines, this.Text(lines[6], 640.0, 470.0, 82, n"Semi-Bold", red, 0.5));

    this.m_logo = this.Picture(r"base\\gameplay\\gui\\widgets\\hud_corpo\\hud_corpo.inkatlas", n"logoArasaka", 316.0, 62.0);
    this.m_outer.Reparent(parent);
  }

  // Where the window is on the screen is measured, because a display's own scale depends on the resolution. True once done.
  private final func Place(window: Vector2) -> Bool {
    let zero: Vector2 = WidgetUtils.LocalToGlobal(this.m_outer, ArchieWindow.Both(0.0));
    let far: Vector2 = WidgetUtils.LocalToGlobal(this.m_outer, ArchieWindow.Both(1000.0));
    let unit: Float = (far.Y - zero.Y) / 1000.0;
    if unit < 0.05 || unit > 20.0 || window.Y < 100.0 {
      return false;
    }
    let pixel: Float = window.Y / 2160.0;
    this.m_sheet.SetScale(ArchieWindow.Both(pixel / unit));
    this.m_sheet.SetTranslation((window.X / 2.0 - 630.0 * pixel - zero.X) / unit, (540.0 * pixel - zero.Y) / unit);
    return true;
  }

  // bar, slid: how far the bar has grown and the window has slid out of it, 0 to 1. count: lines so far.
  // seconds: for the blinking. False as long as it cannot be placed.
  public final func Show(window: Vector2, bar: Float, slid: Float, count: Int32, seconds: Float) -> Bool {
    if this.Place(window) {
      this.m_placed = true;
    }
    if !this.m_placed {
      return false;
    }
    let edge: Float = 152.0 + 976.0 * slid;
    let open: Bool = slid > 0.0;
    let alone: Bool = count >= 7;
    this.m_sheet.SetVisible(bar > 0.0);
    this.m_bar.SetSize(56.0, 513.0 * bar);
    this.m_bar.SetMargin(92.0, 140.0 + 256.5 * (1.0 - bar), 0.0, 0.0);
    this.Cut(this.m_back, open, 152.0, 976.0, 513.0, edge);
    this.Cut(this.m_head, open, 152.0, 976.0, 64.0, edge);
    this.Cut(this.m_frame[0], open, 152.0, 976.0, 3.0, edge);
    this.Cut(this.m_frame[1], open, 152.0, 976.0, 3.0, edge);
    this.Cut(this.m_frame[2], open, 152.0, 976.0, 3.0, edge);
    this.m_frame[3].SetVisible(open);
    this.m_frame[3].SetMargin(edge - 2.0, 139.0, 0.0, 0.0);
    this.Cut(this.m_band[0], open && !alone, 172.0, 950.0, 100.0, edge);
    let i: Int32 = 1;
    while i < ArraySize(this.m_band) {
      this.Cut(this.m_band[i], open && !alone, 172.0, 948.0 - 4.0 * Cast<Float>(i - 1), 4.0, edge);
      i += 1;
    }
    this.Cut(this.m_rule, open && !alone, 172.0, 950.0, 2.0, edge);
    this.m_mark.SetVisible(edge > 275.0);
    this.m_title.SetVisible(edge > 450.0 && this.Phase(seconds, 0.9) < 0.6);
    i = 0;
    while i < ArraySize(this.m_small) {
      this.m_small[i].SetVisible(!alone && edge > 350.0);
      i += 1;
    }

    let filled: Bool = this.Phase(seconds, 0.7) < 0.35;
    let width: Float = this.m_lines[2].GetDesiredWidth() + 32.0;
    if width < 60.0 {
      width = 380.0;
    }
    this.m_box.SetVisible(count > 2 && !alone && filled);
    this.m_box.SetSize(width, 42.0);
    this.m_boxFrame[0].SetSize(width, 2.0);
    this.m_boxFrame[1].SetSize(width, 2.0);
    this.m_boxFrame[3].SetMargin(207.0 + width, 432.0, 0.0, 0.0);
    i = 0;
    while i < 4 {
      this.m_boxFrame[i].SetVisible(count > 2 && !alone);
      i += 1;
    }
    this.m_lines[2].SetTintColor(filled ? ArchieWindow.Dark() : ArchieWindow.Red());
    i = 0;
    while i < 6 {
      this.m_lines[i].SetVisible(count > i && !alone && edge > 820.0);
      i += 1;
    }
    this.m_lines[6].SetVisible(alone && edge > 960.0);

    this.m_logo.SetVisible(alone ? edge > 798.0 : edge > 1104.0);
    this.m_logo.SetMargin(alone ? 482.0 : 788.0, alone ? 262.0 : 228.0, 0.0, 0.0);
    this.m_logo.SetTintColor(alone ? ArchieWindow.Red() : ArchieWindow.Dark());
    return true;
  }

  private final func Phase(seconds: Float, length: Float) -> Float {
    return seconds - length * Cast<Float>(FloorF(seconds / length));
  }

  private final func Cut(widget: ref<inkRectangle>, visible: Bool, left: Float, width: Float, height: Float, edge: Float) -> Void {
    widget.SetVisible(visible && edge > left);
    widget.SetSize(MaxF(0.0, MinF(width, edge - left)), height);
  }

  // For the console: does the lettering exist, and how large is a unit
  public final func Report() -> String {
    let zero: Vector2 = WidgetUtils.LocalToGlobal(this.m_outer, ArchieWindow.Both(0.0));
    let far: Vector2 = WidgetUtils.LocalToGlobal(this.m_outer, ArchieWindow.Both(1000.0));
    return "lettering " + BoolToString(this.m_logo.IsTexturePartExist(n"logoArasaka")) + ", origin " + FloatToString(zero.X) + " "
      + FloatToString(zero.Y) + ", unit " + FloatToString((far.Y - zero.Y) / 1000.0);
  }

  public final func Close() -> Void {
    if !IsDefined(this.m_outer) {
      return;
    }
    this.m_outer.SetVisible(false);
    let parent: wref<inkCompoundWidget> = this.m_outer.GetParentWidget() as inkCompoundWidget;
    if IsDefined(parent) {
      parent.RemoveChild(this.m_outer);
    }
    this.m_outer = null;
  }
}

// The subtitles are always there, also in scenes; the window stands beside them at the top of the same picture.
@addMethod(SubtitlesGameController)
public final func ArchieOpenWindow(title: String, lines: array<String>) -> ref<ArchieWindow> {
  let parent: wref<inkCompoundWidget> = this.GetRootCompoundWidget();
  let above: wref<inkCompoundWidget>;
  let i: Int32 = 0;
  while i < 12 && IsDefined(parent) && !parent.IsA(n"inkVirtualWindow") {
    above = parent.GetParentWidget() as inkCompoundWidget;
    if !IsDefined(above) {
      break;
    }
    parent = above;
    i += 1;
  }
  return ArchieWindow.Open(parent, title, lines);
}

@addMethod(SubtitlesGameController)
public final func ArchieScreen() -> Vector2 {
  let size: Vector2;
  let player: ref<GameObject> = this.GetPlayerControlledObject();
  if IsDefined(player) {
    size = GameInstance.GetUISystem(player.GetGame()).GetCurrentWindowSize();
  }
  return size;
}
