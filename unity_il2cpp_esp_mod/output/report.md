# تقرير تحليل dump.cs - مرشحون ESP

- عدد الأنواع المقروءة: 41196

## أفضل 30 مرشح (كلاس لاعب/عدو محتمل)

### 1. `dev.Scripts.ECS.Morpeh.Features.ClanDistrictFeature.Mono.GuiClanDistrictTeamPlayerItem` - درجة 40
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); حقل اسم لاعب: Name (TextMeshProUGUI) +15; ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `DisconnectIcon` | `GameObject` | `0x20` |
| `MvpIcon` | `GameObject` | `0x28` |
| `LocalPlayerIcon` | `GameObject` | `0x30` |
| `PlayerBackground` | `Image` | `0x38` |
| `Name` | `TextMeshProUGUI` | `0x40` |
| `Position` | `TextMeshProUGUI` | `0x48` |
| `Kills` | `TextMeshProUGUI` | `0x50` |
| `Deaths` | `TextMeshProUGUI` | `0x58` |
| `AddFriendButton` | `Button` | `0x60` |

### 2. `dev.Scripts.ECS.Morpeh.Features.ClanDistrictFeature.Mono.GuiClanDistrictTeamPlayerMvpItem` - درجة 40
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); حقل اسم لاعب: Name (TextMeshProUGUI) +15; ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `Background` | `Image` | `0x20` |
| `MvpIcon` | `GameObject` | `0x28` |
| `MvpAnimations` | `Animation[]` | `0x30` |
| `PlayerIcon` | `GameObject` | `0x38` |
| `CharacterImage` | `RawImage` | `0x40` |
| `SwipeRotator` | `SwipeRotator` | `0x48` |
| `Name` | `TextMeshProUGUI` | `0x50` |
| `Kills` | `TextMeshProUGUI` | `0x58` |
| `Deaths` | `TextMeshProUGUI` | `0x60` |

### 3. `dev.Scripts.ECS.Morpeh.Features.UserEventsFeature.UnityComponents.UserEventInvitePlayersPopupTabGui` - درجة 35
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); يحمل Transform: ItemsRoot +10; ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `ItemsRoot` | `Transform` | `0x20` |
| `EmptyStub` | `GameObject` | `0x28` |
| `SelectedItems` | `HashSet<uint>` | `0x30` |

### 4. `dev.Scripts.ECS.Morpeh.Features.ClanDistrictFeature.Mono.GuiClanDistrictPlayerListPopup` - درجة 35
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); يحمل Transform: TeamParent +10; ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `TeamPrefab` | `GuiClanDistrictPlayerListTeamItem` | `0x20` |
| `TeamParent` | `Transform` | `0x28` |
| `PlayerPrefab` | `GuiClanDistrictTeamPlayerItem` | `0x30` |
| `CloseButton` | `Button[]` | `0x38` |
| `PositionColors` | `Color[]` | `0x40` |

### 5. `dev.Scripts.ECS.Morpeh.Features.ClanDistrictFeature.Mono.GuiClanDistrictPlayerListTeamItem` - درجة 35
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); يحمل Transform: PlayerParent +10; ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `ClanName` | `TextMeshProUGUI` | `0x20` |
| `Position` | `TextMeshProUGUI` | `0x28` |
| `PositionBackground` | `Image` | `0x30` |
| `PlayerParent` | `Transform` | `0x38` |

### 6. `dev.Scripts.GameScripts.VehicleService.TransportServiceStationGameScript` - درجة 35
- يرث من: `GameScript`
- أسباب: حقل دم/Health: _health (Stash<Health>) +35

| الحقل | النوع | Offset |
|---|---|---|
| `_elementId` | `Stash<ElementId>` | `0x20` |
| `_donateShopRequestOpen` | `Stash<DonateShopScreenRequestOpen>` | `0x28` |
| `_vehicleConditionEventBus` | `Stash<VehicleConditionEventBus>` | `0x30` |
| `_velocity` | `Stash<Velocity>` | `0x38` |
| `_vehicle` | `Stash<Vehicle>` | `0x40` |
| `_vehicleServiceMileageUpdate` | `Stash<VehicleServiceMileageUpdate>` | `0x48` |
| `_health` | `Stash<Health>` | `0x50` |
| `_checkpointBrakingVehicle` | `Stash<CheckpointBrakingVehicle>` | `0x58` |
| `_generalSettingsComponent` | `Stash<GeneralSettingsComponent>` | `0x60` |
| `_serviceStationCheckpoint` | `Stash<ServiceStationCheckpoint>` | `0x68` |
| `_destroy` | `Stash<Destroy>` | `0x70` |
| `_world` | `World` | `0x78` |
| `_locator` | `CanvasLayerLocator` | `0x80` |
| `_soundFactory` | `SoundFactorySystem` | `0x88` |
| `_service` | `MetaClientWrapper` | `0x90` |
| `_checkpointFactorySystem` | `ICheckpointFactory` | `0x98` |
| `_elementStorage` | `ElementStorage` | `0xA0` |
| `_checkpointSettings` | `CheckpointSettings` | `0xA8` |
| `_hudMapElementFactory` | `HudMapElementFactorySystem` | `0xB0` |
| `_clientConfig` | `ClientConfig` | `0xB8` |
| `UiInstancePrefabName` | `string` | `-` |
| `_currentCarOnStationId` | `EntityIdModel` | `0xC4` |
| `_instance` | `UiInstance<GuiTransportServiceStationComponent>` | `0xD0` |
| `_checkpoints` | `List<Entity>` | `0xD8` |

### 7. `dev.Scripts.GameScripts.AdminPanel.GuiSearchPlayersSanctionsComponent` - درجة 35
- يرث من: `UiComponentMonoBehaviour<GuiSearchPlayersSanctionsComponent>`
- أسباب: الاسم يحتوي 'player' (+15); يحمل Transform: _channelMuteTogglesParent +10; ويرث من UiComponentMonoBehaviour<GuiSearchPlayersSanctionsComponent> +10

| الحقل | النوع | Offset |
|---|---|---|
| `_OpenSanctionsFieldsGroup` | `ToggleGroup` | `0x38` |
| `_OpenViolationsButton` | `Toggle` | `0x40` |
| `_OpenMuteField` | `Toggle` | `0x48` |
| `_OpenDisarmField` | `Toggle` | `0x50` |
| `_OpenBanField` | `Toggle` | `0x58` |
| `_OpenBanDeviceField` | `Toggle` | `0x60` |
| `_OpenBanAllField` | `Toggle` | `0x68` |
| `_OpenKickField` | `Toggle` | `0x70` |
| `_UnMuteButton` | `Toggle` | `0x78` |
| `_RemoveDisarmButton` | `Toggle` | `0x80` |
| `_OpenJailField` | `Toggle` | `0x88` |
| `_RemoveFromJailButton` | `Toggle` | `0x90` |
| `_ViolationsField` | `GameObject` | `0x98` |
| `_MuteField` | `GameObject` | `0xA0` |
| `_DisarmField` | `GameObject` | `0xA8` |
| `_BanField` | `GameObject` | `0xB0` |
| `_KickField` | `GameObject` | `0xB8` |
| `_JailField` | `GameObject` | `0xC0` |
| `_violationRuleDropdown` | `ZaebisDropdown` | `0xC8` |
| `_violationReasonField` | `TMP_InputField` | `0xD0` |
| `_setViolationButton` | `Button` | `0xD8` |
| `_MuteTimeField` | `TMP_InputField` | `0xE0` |
| `_MuteReasonField` | `TMP_InputField` | `0xE8` |
| `_MuteButton` | `Button` | `0xF0` |
| `_DisarmTimeField` | `TMP_InputField` | `0xF8` |
| `_DisarmReasonField` | `TMP_InputField` | `0x100` |
| `_DisarmButton` | `Button` | `0x108` |
| `_BanTimeField` | `TMP_InputField` | `0x110` |
| `_BanReasonField` | `TMP_InputField` | `0x118` |
| `_BanButton` | `Button` | `0x120` |
| `_KickReasonField` | `TMP_InputField` | `0x128` |
| `_KickButton` | `Button` | `0x130` |
| `_JailTimeField` | `TMP_InputField` | `0x138` |
| `_JailReasonField` | `TMP_InputField` | `0x140` |
| `_JailButton` | `Button` | `0x148` |
| `_openChannelMuteField` | `Toggle` | `0x150` |
| `_channelMuteField` | `GameObject` | `0x158` |
| `_channelMuteToggleTemplateComponent` | `GuiChannelMuteToggleComponent` | `0x160` |
| `_channelMuteTogglesParent` | `Transform` | `0x168` |
| `_channelMuteTimeField` | `TMP_InputField` | `0x170` |
| `_channelMuteReasonField` | `TMP_InputField` | `0x178` |
| `_channelMuteButton` | `Button` | `0x180` |
| `_mutableChannels` | `ChatChannelType[]` | `0x188` |
| `_selectAllChannelToggle` | `Toggle` | `0x1A0` |
| `OnKick` | `Action<string>` | `0x1B0` |
| `OnRemoveMute` | `Action` | `0x1D8` |
| `OnRemoveDisarm` | `Action` | `0x1E0` |
| `OnRemoveJail` | `Action` | `0x1E8` |

### 8. `dev.Scripts.ECS.Morpeh.Features.ProfileFeature.GuiComponents.GuiProfileScreenCharacterTabComponent` - درجة 34
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'character' (+14); يحمل Transform: docsParent +10; ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `pedNameText` | `LocalizedUiText` | `0x20` |
| `pedSurnameText` | `LocalizedUiText` | `0x28` |
| `pedAgeText` | `TextMeshProUGUI` | `0x30` |
| `pedSexText` | `LocalizedUiText` | `0x38` |
| `gangOrFractionText` | `LocalizedUiText` | `0x40` |
| `pedImage` | `GuiContentImageComponent` | `0x48` |
| `docsParent` | `Transform` | `0x50` |
| `docsItemPrefab` | `GameObject` | `0x58` |
| `benefitsPanel` | `GuiProfileBenefitsComponent` | `0x60` |
| `documents` | `List<GameObject>` | `0x68` |
| `phoneNumber` | `TextMeshProUGUI` | `0x70` |
| `buyPhoneNumberButton` | `Button` | `0x78` |

### 9. `Lightbug.CharacterControllerPro.Core.CharacterCollisions` - درجة 34
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'character' (+14); يحمل Transform: Transform +10; ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `<CharacterActor>k__BackingField` | `CharacterActor` | `0x20` |
| `<PhysicsComponent>k__BackingField` | `PhysicsComponent` | `0x28` |
| `Transform` | `Transform` | `0x40` |

### 10. `dev.Scripts.Models.Messages.SpecificMessages.AdminPanel.SearchPlayerFilterMessage` - درجة 30
- يرث من: `INetworkMessage`
- أسباب: الاسم يحتوي 'player' (+15); حقل اسم لاعب: Nickname (string) +15

| الحقل | النوع | Offset |
|---|---|---|
| `DigitalId` | `Nullable<uint>` | `0x10` |
| `Uuid` | `string` | `0x18` |
| `Nickname` | `string` | `0x20` |
| `GlobalSearch` | `bool` | `0x28` |
| `Offset` | `int` | `0x2C` |
| `Limit` | `int` | `0x30` |

### 11. `dev.Scripts.ECS.Morpeh.Features.TradingPlatformFeature.Models.TradingPlatformPlayerModel` - درجة 30
- يرث من: `IWriteable`
- أسباب: الاسم يحتوي 'player' (+15); حقل اسم لاعب: Name (string) +15

| الحقل | النوع | Offset |
|---|---|---|
| `Id` | `string` | `0x10` |
| `PlayerDigitalId` | `uint` | `0x18` |
| `Name` | `string` | `0x20` |
| `PedElementModel` | `ElementModel` | `0x28` |
| `PhoneNumber` | `uint` | `0x2C` |
| `IsOnline` | `bool` | `0x30` |

### 12. `GooglePlayGames.BasicApi.Player` - درجة 30
- يرث من: `PlayGamesUserProfile`
- أسباب: اسم الكلاس يطابق كلمة لاعب (+30)

| الحقل | النوع | Offset |
|---|---|---|

### 13. `dev.Scripts.ECS.Morpeh.Features.RegionListWindowFeature.Models.ServerCharacterModel` - درجة 29
- يرث من: `-`
- أسباب: الاسم يحتوي 'character' (+14); حقل اسم لاعب: Nickname (string) +15

| الحقل | النوع | Offset |
|---|---|---|
| `Nickname` | `string` | `0x10` |
| `Level` | `int` | `0x18` |

### 14. `dev.Scripts.ECS.Morpeh.Features.SettingsFeature.ScriptableObjects.CharacterRig` - درجة 29
- يرث من: `-`
- أسباب: الاسم يحتوي 'character' (+14); حقل اسم لاعب: Name (string) +15

| الحقل | النوع | Offset |
|---|---|---|
| `Name` | `string` | `0x10` |
| `Lights` | `List<CharacterRigLight>` | `0x18` |

### 15. `TMPro.TMP_SpriteCharacter` - درجة 29
- يرث من: `TMP_TextElement`
- أسباب: الاسم يحتوي 'character' (+14); حقل اسم لاعب: m_Name (string) +15

| الحقل | النوع | Offset |
|---|---|---|
| `m_Name` | `string` | `0x30` |
| `m_HashCode` | `int` | `0x38` |

### 16. `UnityEngine.TextCore.Text.SpriteCharacter` - درجة 29
- يرث من: `TextElement`
- أسباب: الاسم يحتوي 'character' (+14); حقل اسم لاعب: m_Name (string) +15

| الحقل | النوع | Offset |
|---|---|---|
| `m_Name` | `string` | `0x30` |

### 17. `UnityEngine.TextCore.Text.Character` - درجة 28
- يرث من: `TextElement`
- أسباب: اسم الكلاس يطابق كلمة لاعب (+28)

| الحقل | النوع | Offset |
|---|---|---|

### 18. `dev.Scripts.ECS.Morpeh.Features.LeaderboardFeature.Models.LeaderboardPlayerModel` - درجة 27
- يرث من: `IWriteable`
- أسباب: الاسم يحتوي 'player' (+15); حقل فريق/Team: Faction (int) +12

| الحقل | النوع | Offset |
|---|---|---|
| `Id` | `string` | `0x10` |
| `PlayerDigitalId` | `uint` | `0x18` |
| `IsPlayer` | `bool` | `0x1C` |
| `Position` | `int` | `0x20` |
| `IsRewardClaimed` | `bool` | `0x24` |
| `Icon` | `IconModel` | `0x28` |
| `FullName` | `string` | `0x30` |
| `Faction` | `int` | `0x38` |
| `ClanId` | `string` | `0x40` |
| `ClanName` | `string` | `0x48` |
| `PositionModel` | `LeaderboardPositionModel` | `0x50` |
| `Border` | `UserProfileItemVisualReference` | `0x58` |

### 19. `.JoystickPlayerExample` - درجة 25
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `speed` | `float` | `0x20` |
| `variableJoystick` | `VariableJoystick` | `0x28` |
| `rb` | `Rigidbody` | `0x30` |

### 20. `Enviro.EnviroMirrorPlayer` - درجة 25
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|

### 21. `Assets.dev.Scripts.GUI.MonoBehaviourComponents.GuiPoliceEfficiencyPlayersComponent` - درجة 25
- يرث من: `UiComponentMonoBehaviour<GuiPoliceEfficiencyPlayersComponent>`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من UiComponentMonoBehaviour<GuiPoliceEfficiencyPlayersComponent> +10

| الحقل | النوع | Offset |
|---|---|---|
| `_RootItem` | `GameObject` | `0x38` |
| `_TemplateItem` | `GameObject` | `0x40` |

### 22. `dev.Scripts.IBCC_Peds.Variants.PedClothesVariantData` - درجة 25
- يرث من: `MonoBehaviour`
- أسباب: حقل اسم لاعب: Name (string) +15; ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `Name` | `string` | `0x20` |
| `SkinnedMeshRenderers` | `SkinnedMeshRenderer[]` | `0x28` |
| `MappedBoneIndices` | `BoneIndicesMapping[]` | `0x30` |

### 23. `dev.Scripts.GUI.MonoBehaviourComponents.ResourceManagement.GuiPlayerResourceComponent` - درجة 25
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `resourceType` | `ItemPropertyType` | `0x20` |
| `icon` | `GuiContentImageComponent` | `0x28` |
| `formatText` | `bool` | `0x30` |
| `_localizationKey` | `string` | `0x38` |
| `targetText` | `TextMeshProUGUI` | `0x40` |
| `animationDelay` | `float` | `0x48` |
| `animationDuration` | `float` | `0x4C` |
| `_animateValues` | `bool` | `0x50` |
| `_tween` | `Tween` | `0x58` |
| `_parameter` | `LocalizationParameter` | `0x60` |
| `_animationStartValue` | `long` | `0x70` |
| `_value` | `long` | `0x78` |
| `hasLocalizationKey` | `bool` | `0x80` |
| `_secondValue` | `long` | `0x88` |
| `_hasSecondValue` | `bool` | `0x90` |

### 24. `dev.Scripts.GUI.MonoBehaviourComponents.RealEstate.GuiNearSearchPlayersPopupComponent` - درجة 25
- يرث من: `UiComponentMonoBehaviour<GuiNearSearchPlayersPopupComponent>`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من UiComponentMonoBehaviour<GuiNearSearchPlayersPopupComponent> +10

| الحقل | النوع | Offset |
|---|---|---|
| `choosePlayerPanel` | `GameObject` | `0x38` |
| `selectCostPanel` | `GameObject` | `0x40` |
| `searchInputField` | `TMP_InputField` | `0x48` |
| `clearSearchInputButton` | `Button` | `0x50` |
| `searchButton` | `Button` | `0x58` |
| `nearbyPlayerList` | `GuiRealEstateBuyersListComponent` | `0x60` |
| `foundPlayerList` | `GuiRealEstateBuyersListComponent` | `0x68` |
| `selectPlayerButton` | `Button` | `0x70` |
| `salesTaxInfoText` | `LocalizedUiText` | `0x78` |
| `taxInfoText` | `LocalizedUiText` | `0x80` |
| `taxAmountText` | `TMP_Text` | `0x88` |
| `priceSelector` | `GuiPriceSelectorComponent` | `0x90` |
| `choosePlayerButton` | `Button` | `0x98` |
| `saleButton` | `Button` | `0xA0` |
| `_titleLabels` | `LocalizedUiText[]` | `0xA8` |
| `CloseButtonPressed` | `Action` | `0xB0` |
| `GetNearbyPlayersPressed` | `Action` | `0xB8` |
| `FindPlayersPressed` | `Action<string>` | `0xC0` |
| `SelectPlayerPressed` | `Action<EntityIdModel>` | `0xC8` |
| `SelectedPriceChanged` | `Action<long>` | `0xD0` |
| `_selectedPlayerId` | `EntityIdModel` | `0xE0` |

### 25. `dev.Scripts.GUI.MonoBehaviourComponents.RealEstate.GuiRealEstatePlayerBuyerItemComponent` - درجة 25
- يرث من: `UiComponentMonoBehaviour<GuiRealEstatePlayerBuyerItemComponent>`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من UiComponentMonoBehaviour<GuiRealEstatePlayerBuyerItemComponent> +10

| الحقل | النوع | Offset |
|---|---|---|
| `toggle` | `Toggle` | `0x38` |
| `playerNameText` | `TMP_Text` | `0x40` |
| `playerDistanceText` | `TMP_Text` | `0x48` |
| `SelectPlayerPressed` | `Action<EntityIdModel>` | `0x50` |
| `_playerModel` | `NearbyPlayerModel` | `0x58` |

### 26. `dev.Scripts.GUI.MonoBehaviourComponents.RealEstate.GuiRealEstatePurchaseOfferFromPlayerComponent` - درجة 25
- يرث من: `UiComponentMonoBehaviour<GuiRealEstatePurchaseOfferFromPlayerComponent>`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من UiComponentMonoBehaviour<GuiRealEstatePurchaseOfferFromPlayerComponent> +10

| الحقل | النوع | Offset |
|---|---|---|
| `timer` | `GuiTimerNotificationComponent` | `0x38` |
| `descriptionText` | `LocalizedUiText` | `0x40` |
| `baseCostText` | `TMP_Text` | `0x48` |
| `costText` | `TMP_Text` | `0x50` |
| `buyButton` | `Button` | `0x58` |
| `lifeTime` | `float` | `0x60` |
| `CloseButtonPressed` | `Action` | `0x68` |
| `BuyButtonPressed` | `Action` | `0x70` |

### 27. `dev.Scripts.GUI.MonoBehaviourComponents.HUD.MoneyTransfer.GuiMoneyTransferPlayerItemComponent` - درجة 25
- يرث من: `UiComponentMonoBehaviour<GuiMoneyTransferPlayerItemComponent>`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من UiComponentMonoBehaviour<GuiMoneyTransferPlayerItemComponent> +10

| الحقل | النوع | Offset |
|---|---|---|
| `playerNicknameText` | `LocalizedUiText` | `0x38` |
| `playerDistanceText` | `LocalizedUiText` | `0x40` |
| `itemButton` | `Button` | `0x48` |
| `listPanel` | `GameObject` | `0x50` |
| `minAmountText` | `LocalizedUiText` | `0x58` |
| `maxAmountText` | `LocalizedUiText` | `0x60` |
| `amountInputField` | `TMP_InputField` | `0x68` |
| `amountErrorPanel` | `ErrorPanel` | `0x70` |
| `moneyTransferButton` | `Button` | `0x78` |
| `playerId` | `EntityIdModel` | `0x80` |

### 28. `dev.Scripts.ECS.Morpeh.Features.VideoClipPlayerFeature.UnityComponents.GuiVideoClipPlayerWindow` - درجة 25
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `videoPlayer` | `VideoPlayer` | `0x20` |
| `skipButton` | `Button` | `0x28` |
| `subtitles` | `LocalizedUiText` | `0x30` |
| `backgroundSubtitles` | `Image` | `0x38` |
| `target` | `RawImage` | `0x40` |
| `_currentVideoKey` | `string` | `0x48` |
| `_currentRequest` | `AssetRequest<VideoClip>` | `0x50` |
| `_pendingAudioRequest` | `AssetRequest<AudioClip>` | `0x60` |
| `_pendingAudioVolume` | `float` | `0x70` |
| `_currentAudioEntity` | `Entity` | `0x78` |
| `_loadingMenuEntity` | `Entity` | `0x80` |
| `_isPlayBlocked` | `Func<bool>` | `0x88` |
| `_renderTexture` | `RenderTexture` | `0x90` |
| `OnVideoEnded` | `Action<string>` | `0x98` |
| `OnVideoStarted` | `Action` | `0xA0` |

### 29. `dev.Scripts.ECS.Morpeh.Features.UserProfileUiFeature.Views.UserProfilePlayerCardView` - درجة 25
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `_icon` | `GuiContentImageComponent` | `0x20` |
| `_frameIcon` | `GuiContentImageComponent` | `0x28` |
| `_frameBgIcon` | `GuiContentImageComponent` | `0x30` |
| `_levelTmp` | `LocalizedUiText` | `0x38` |
| `_levelIcon` | `GuiContentImageComponent` | `0x40` |
| `_nameTmp` | `LocalizedUiText` | `0x48` |
| `FactionClanPanel` | `UserProfileFactionClanPanel` | `0x50` |
| `_titlePanel` | `UserProfileTitlePanelView` | `0x58` |
| `_backgroundIcon` | `GuiContentImageComponent` | `0x60` |
| `HasOnlineState` | `bool` | `0x68` |
| `OnlineStateObject` | `GameObject` | `0x70` |
| `_blockedImageGameObject` | `GameObject` | `0x78` |
| `_quoteText` | `LocalizedUiText` | `0x80` |
| `_quotePanel` | `GameObject` | `0x88` |
| `_quoteButton` | `Button` | `0x90` |
| `_hasFavoriteIndicator` | `bool` | `0x98` |
| `_favoriteIndicator` | `GameObject` | `0xA0` |
| `_newItemsIndicationView` | `IndicationView` | `0xA8` |
| `_editIcons` | `GameObject[]` | `0xB0` |
| `_initPosition` | `Vector2` | `0xB8` |
| `_editPosition` | `Vector2` | `0xC0` |
| `_rectTransform` | `RectTransform` | `0xC8` |
| `_editIconsStatesBeforeScreenshot` | `bool[]` | `0xD0` |
| `_newItemsIndicationStateBeforeScreenshot` | `bool` | `0xD8` |

### 30. `dev.Scripts.ECS.Morpeh.Features.UserEventsFeature.UnityComponents.UserEventInvitePlayersPopupGui` - درجة 25
- يرث من: `MonoBehaviour`
- أسباب: الاسم يحتوي 'player' (+15); ويرث من MonoBehaviour +10

| الحقل | النوع | Offset |
|---|---|---|
| `CloseButtons` | `Button[]` | `0x20` |
| `InviteButton` | `Button` | `0x28` |
| `FilterNameInputField` | `TMP_InputField` | `0x30` |
| `ItemPrefab` | `UserEventInvitePlayersPopupItemGui` | `0x38` |
| `TabData` | `UserEventInvitePlayersPopupTabData[]` | `0x40` |
| `CurrentTab` | `UserEventInvitePlayersPopupTabGui` | `0x48` |

## مديري قوائم اللاعبين (مصدر بديل للتجميع)
- `dev.Scripts.IBCC_Peds.Variants.PedClothesData.VariantsData` : `PedClothesVariantData[]` (Offset 0x70)
- `dev.Scripts.Models.Messages.SpecificMessages.AdminPanel.BanListPlayersBaseListMessage.Players` : `List<BanListPlayerBaseItemMessage>` (Offset 0x10)
- `dev.Scripts.Models.Messages.SpecificMessages.AdminPanel.BanListPlayersFullListMessage.Players` : `List<BanListPlayerFullItemMessage>` (Offset 0x10)
- `dev.Scripts.Models.Messages.SpecificMessages.AdminPanel.SearchPlayersBaseInfoListMessage.Players` : `List<SearchPlayerBaseInfoItemMessage>` (Offset 0x10)
- `dev.Scripts.Models.Messages.SpecificMessages.AdminPanel.SearchPlayersFullInfoListMessage.Players` : `List<SearchPlayerFullInfoItemMessage>` (Offset 0x10)
- `dev.Scripts.GUI.MonoBehaviourComponents.HUD.MoneyTransfer.GuiHudMoneyTransferComponent.searchPlayerItems` : `List<GuiMoneyTransferPlayerItemComponent>` (Offset 0x90)
- `dev.Scripts.GUI.MonoBehaviourComponents.HUD.MoneyTransfer.GuiHudMoneyTransferComponent.aroundPlayerItems` : `List<GuiMoneyTransferPlayerItemComponent>` (Offset 0x98)
- `dev.Scripts.ECS.Morpeh.Features.WorldPvpFeature.Datagrams.WorldPvpAllZonesInfoDatagram.PlayerClanRewardsInfos` : `List<WorldPvpPlayerClanRewardsNetworkMessage>` (Offset 0x8)
- `dev.Scripts.ECS.Morpeh.Features.WorldPvpFeature.Components.WorldPvpAllZonesInfo.PlayerClanRewardsInfos` : `List<WorldPvpPlayerClanRewardsNetworkMessage>` (Offset 0x8)
- `dev.Scripts.ECS.Morpeh.Features.UserEventsFeature.UnityComponents.UserEventInvitePlayersPopupGui.TabData` : `UserEventInvitePlayersPopupTabData[]` (Offset 0x40)
- `dev.Scripts.ECS.Morpeh.Features.UserEventsFeature.Datagrams.UserEventInvitePlayersResponseDatagram.Players` : `List<UserEventsInviteListPlayerModel>` (Offset 0x0)
- `dev.Scripts.ECS.Morpeh.Features.SmugglingProductionFeature.Datagrams.SmugglingProductionStatisticsLeaderboardResponseDatagram.Players` : `SmugglingProductionStatisticsDayPlayerNetworkMessage[]` (Offset 0x0)
- `dev.Scripts.ECS.Morpeh.Features.PlayerWorldBehaviourFeature.Models.PlayerWorldBehaviourModel.Data` : `List<PlayerWorldBehaviourConcreteModel>` (Offset 0x10)
- `dev.Scripts.ECS.Morpeh.Features.LeaderboardsHubFeature.UnityComponents.Bandits.LeaderboardsHubBanditsSeasonHistoryPopupView.Bandits` : `List<GuiLeaderboardPlayer>` (Offset 0x40)
- `dev.Scripts.ECS.Morpeh.Features.LeaderboardFeature.Unity.GuiLeaderboard.Players` : `List<GuiLeaderboardPlayer>` (Offset 0x90)
- `dev.Scripts.ECS.Morpeh.Features.LeaderboardFeature.Models.LeaderboardModel.Players` : `List<LeaderboardPlayerModel>` (Offset 0x10)
- `dev.Scripts.ECS.Morpeh.Features.LeaderboardFeature.Datagrams.LeaderboardDatagram.Players` : `List<LeaderboardPlayerModel>` (Offset 0x8)
- `dev.Scripts.ECS.Morpeh.Features.FriendsFeature.Systems.Radial.RadiaFriendsInviteUiUpdateNearSystem._filteredPlayers` : `List<NearbyPlayerModel>` (Offset 0x38)
- `dev.Scripts.ECS.Morpeh.Features.FriendsFeature.Datagrams.Search.FriendsSearchPlayersResponseDatagram.Players` : `List<FriendsSearchPlayerInfoModel>` (Offset 0x0)
- `dev.Scripts.ECS.Morpeh.Features.ClansFeature.Datagrams.SyncOnlineClanPlayersDatagram.Models` : `List<SyncOnlineClanPlayerNetworkModel>` (Offset 0x0)
- `dev.Scripts.ECS.Morpeh.Features.ClanMentoringFeature.Datagrams.MentoringInviteListStcDatagram.Players` : `List<MentoringPlayerNetworkModel>` (Offset 0x10)
- `dev.Scripts.ECS.Morpeh.Features.ClanMentoringFeature.Components.SearchMentorUI.MentoringSearchMentorPopup.Mentors` : `List<MentoringPlayerNetworkModel>` (Offset 0x0)
- `dev.Scripts.ECS.Morpeh.Features.ClanLeaderboardFeature.Models.ClanLeaderboardSubPanelData.DailyLeaderboard` : `List<ClanDailyLeaderboardPlayerItemModel>` (Offset 0x30)
- `dev.Scripts.ECS.Morpeh.Features.ClanDistrictFeature.Datagrams.ClanDistrictCaptureClanScoreResultDatagram.Players` : `List<ClanDistrictCapturePlayerScoreDatagram>` (Offset 0x18)
- `dev.Scripts.ECS.Morpeh.Features.ClanDailyLeaderboardFeature.Datagrams.ClanDailyLeaderboardResponseDatagram.Leaderboard` : `List<ClanDailyLeaderboardPlayerModel>` (Offset 0x0)
- `dev.Scripts.ECS.Morpeh.Features.ClanCollisionFeature.Mono.GuiClanCollisionInfoScreen.PlayersPanels` : `GuiClanCollisionPlayerPanel[]` (Offset 0x88)
- `dev.Scripts.ECS.Morpeh.Features.ClanCollisionFeature.Mono.GuiClanCollisionInfoScreen.OpponentPlayersPanels` : `GuiClanCollisionPlayerPanel[]` (Offset 0x90)
- `dev.Scripts.ECS.Morpeh.Features.ClanCollisionFeature.Datagrams.ClanCollisionResponseRatePageDatagram.MembersInfo` : `ClanCollisionPlayerInfoMessage[]` (Offset 0x70)
- `dev.Scripts.ECS.Morpeh.Features.ClanCollisionFeature.Datagrams.Messages.ClanCollisionFinishedStateInfoMessage.OurTopPlayers` : `ClanCollisionPlayerInfoMessage[]` (Offset 0x28)
- `dev.Scripts.ECS.Morpeh.Features.ClanCollisionFeature.Datagrams.Messages.ClanCollisionFinishedStateInfoMessage.OpponentTopPlayers` : `ClanCollisionPlayerInfoMessage[]` (Offset 0x30)
- `dev.Scripts.ECS.Morpeh.Features.ClanCollisionFeature.Datagrams.Messages.ClanCollisionInProgressStateInfoMessage.OurTopPlayers` : `ClanCollisionPlayerInfoMessage[]` (Offset 0x28)
- `dev.Scripts.ECS.Morpeh.Features.ClanCollisionFeature.Datagrams.Messages.ClanCollisionInProgressStateInfoMessage.OpponentTopPlayers` : `ClanCollisionPlayerInfoMessage[]` (Offset 0x30)
- `dev.Scripts.ECS.Morpeh.Features.SettingsFeature.ScriptableObjects.CharacterRigLibrary.Rigs` : `List<CharacterRig>` (Offset 0x18)
- `dev.Scripts.ECS.Morpeh.Features.SettingsFeature.ScriptableObjects.CharacterRig.Lights` : `List<CharacterRigLight>` (Offset 0x18)
- `dev.Scripts.GameScripts.AdminPanel.GuiBanListPanelComponent._actualPlayers` : `List<GuiBanPlayerInfoComponent>` (Offset 0x120)
- `dev.Scripts.GameScripts.AdminPanel.GuiSearchPlayersPanelComponent._actualPlayers` : `List<UiInstance<GuiPlayerInfoComponent>>` (Offset 0x180)
- `UnityEngine.LowLevel.PlayerLoopSystem.subSystemList` : `PlayerLoopSystem[]` (Offset 0x8)
- `UnityEngine.Networking.PlayerConnection.PlayerEditorConnectionEvents.messageTypeSubscribers` : `List<PlayerEditorConnectionEvents.MessageTypeSubscribers>` (Offset 0x10)
- `TMPro.TMP_FontAsset.m_CharacterTable` : `List<TMP_Character>` (Offset 0xC0)
- `TMPro.TMP_FontAsset.m_CharactersToAdd` : `List<TMP_Character>` (Offset 0x1F8)
- `TMPro.TMP_SpriteAsset.m_SpriteCharacterTable` : `List<TMP_SpriteCharacter>` (Offset 0xB0)
- `TMPro.TMP_Text.m_internalCharacterInfo` : `TMP_CharacterInfo[]` (Offset 0x488)
- `TMPro.TMP_TextInfo.characterInfo` : `TMP_CharacterInfo[]` (Offset 0x38)
- `UnityEngine.TextCore.Text.FontAsset.m_CharacterTable` : `List<Character>` (Offset 0x128)
- `UnityEngine.TextCore.Text.FontAsset.m_CharactersToAdd` : `List<Character>` (Offset 0x1D0)
- `UnityEngine.TextCore.Text.SpriteAsset.m_SpriteCharacterTable` : `List<SpriteCharacter>` (Offset 0xB0)
- `Cysharp.Threading.Tasks.PlayerLoopHelper.runners` : `PlayerLoopRunner[]` (Offset 0x30)
- `Cysharp.Threading.Tasks.Internal.PlayerLoopRunner.loopItems` : `IPlayerLoopItem[]` (Offset 0x38)
