@addMethod(ShardNotificationController)
public final func ArchieOnShardPopupOpened(title: String) -> Void {
}

@wrapMethod(ShardNotificationController)
protected cb func OnInitialize() -> Bool {
  let result: Bool = wrappedMethod();
  this.ArchieOnShardPopupOpened(inkTextRef.GetText(this.m_titleRef));
  return result;
}
