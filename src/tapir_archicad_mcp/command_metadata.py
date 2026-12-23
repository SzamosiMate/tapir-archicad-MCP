"""Reviewed command contracts for the pinned multiconn release.

Commands answer their input list in order, one result per item, so every command with an input and a result list
declares it as positional. An exception declares its result list only and gives the reason.
Signatures cover the release description and transitive parameter/result models.
See the command-metadata skill for targeted updates.
"""

from tapir_archicad_mcp.results.contracts import CommandMetadata, OutcomeList, Positional, Presentation

SIZE_BASED = Presentation.SIZE_BASED
HANDLE_PREFERRED = Presentation.HANDLE_PREFERRED

COMMAND_METADATA: dict[tuple[str, str], CommandMetadata] = {
    ("custom", "QueryElements"): CommandMetadata(
        HANDLE_PREFERRED, count_field="elements", reason="Returns matching IDs."
    ),
    ("custom", "MenuAction"): CommandMetadata(
        SIZE_BASED, reason="Every instance-specific menu_<id> runs one action or toggle; its small status is inline."
    ),
    ("tapir", "ActivateDesignOptionsInCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionsToActivate", "executionResults", ("FailedExecutionResult",)),
        reviewed="318a17017739f7b93ae5",
    ),
    ("tapir", "ActivateLayerCombination"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="d8ddde7a2f0183d49a43"
    ),
    ("tapir", "AddCommentToIssue"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="9b5f0660ca6d150574c4"
    ),
    ("tapir", "AddFilesToEmbeddedLibrary"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("files", "executionResults", ("FailedExecutionResult",)),
        reviewed="4cfbfe74e0ac9b713565",
    ),
    ("tapir", "AddLibraries"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="30fb6f4b1e1f34325937"
    ),
    ("tapir", "AddLoadCasesToLoadCombination"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadFactors", "executionResults", ("FailedExecutionResult",)),
        reviewed="c019af947d4ce2e71007",
    ),
    ("tapir", "AddMEPPreferenceTableRows"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("rows", "executionResults", ("FailedExecutionResult",)),
        reviewed="6f56e0daca9a2a68bdd4",
    ),
    ("tapir", "AddPropertyToAttributes"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="f60a576be92916bd8835"
    ),
    ("tapir", "AlignElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="4f3f533ecf650b54edb3",
    ),
    ("tapir", "ApplyFavoriteToToolDefault"): CommandMetadata(SIZE_BASED, reviewed="4cf3e2a1c979c5bbcd4a"),
    ("tapir", "ApplyFavoritesToElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favorites", "executionResults", ("FailedExecutionResult",)),
        reviewed="04f2b815c92a7f244633",
    ),
    ("tapir", "ApplyFavoritesToElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reason="Results follow elements; with favoritesToApply they follow that list instead, and with a filter the elements found.",
        reviewed="179b7be5f504169e7ac1",
    ),
    ("tapir", "AttachElementsToIssue"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="d0932431ad64de769c91"
    ),
    ("tapir", "BreakHotlinkNodes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkNodes", "executionResults", ("FailedExecutionResult",)),
        reviewed="18b9a264d9adb0810382",
    ),
    ("tapir", "CalculateSunPosition"): CommandMetadata(SIZE_BASED, reviewed="09991e6d2a05b6338e1a"),
    ("tapir", "CanMoveElementsToDesignOptions"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "canMoveElements", ("DesignOptionMoveCapability",)),
        reviewed="df8e4ae0069e77cd605f",
    ),
    ("tapir", "CaptureElementState"): CommandMetadata(SIZE_BASED, reviewed="7dd67f451dd866c51022"),
    ("tapir", "Change3DStyles"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("styles", "executionResults", ("FailedExecutionResult",)),
        reviewed="ba3c2a9d8e8e22aef0eb",
    ),
    ("tapir", "ChangeAddOnViewpoints"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("viewpoints", "executionResults", ("FailedExecutionResult",)),
        reviewed="d10791191572b4213503",
    ),
    ("tapir", "ChangeDrawingLink"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("drawingsWithNewLinks", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="e4855461b3013c30822f",
    ),
    ("tapir", "ChangeFavorite"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="17da1b12aa37278bf466"
    ),
    ("tapir", "ChangeHotlinkInstances"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkInstances", "executionResults", ("FailedExecutionResult",)),
        reviewed="3d631cd72b945b128db2",
    ),
    ("tapir", "ChangeHotlinkNodes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkNodes", "executionResults", ("FailedExecutionResult",)),
        reason="Results carry the node ID after the relink, which UpdateHotlinks needs.",
        reviewed="bb0bd9d74e29fb41a6f2",
    ),
    ("tapir", "ChangeLayoutSubsetSettings"): CommandMetadata(
        SIZE_BASED, positional=Positional("subsets", "subsets", ("ErrorItem",)), reviewed="e2d2e904eac215b18a21"
    ),
    ("tapir", "ChangeLibraryPartOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithLibraryPart", "executionResults", ("FailedExecutionResult",)),
        reviewed="065697a5ebc883bc9de4",
    ),
    ("tapir", "ChangeSelectionOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(
            OutcomeList("executionResultsOfAddToSelection", ("FailedExecutionResult",)),
            OutcomeList("executionResultsOfRemoveFromSelection", ("FailedExecutionResult",)),
        ),
        reason="Separate additions and removals yield independent outcome lists.",
        reviewed="da1e132622969924e95e",
    ),
    ("tapir", "ChangeTextContent"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("contentChanges", "executionResults", ("FailedExecutionResult",)),
        reviewed="2951878e2aeddadd9fbc",
    ),
    ("tapir", "ChangeWindow"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="714d328191faed2e51f3"
    ),
    ("tapir", "CheckLibraries"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="0f9011fc61274eeb1e2f"
    ),
    ("tapir", "CheckMEPPortConnectability"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("portPairs", "results", ("ErrorItem",)),
        reviewed="0cc0f556724cbfb1ea5d",
    ),
    ("tapir", "CheckPropertyValues"): CommandMetadata(
        SIZE_BASED,
        reason="Each check result can carry its own error, so no item is a failure.",
        reviewed="b6b6b34ea17e3d2b553d",
    ),
    ("tapir", "CloseWindows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("windows", "executionResults", ("FailedExecutionResult",)),
        reviewed="3167b412a10b66a581d5",
    ),
    ("tapir", "CompareLibraryPartUnIds"): CommandMetadata(SIZE_BASED, reviewed="251b5fe275f675de6df8"),
    ("tapir", "ConnectMEPElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("connectionsData", "connectionResults", ("ErrorItem",)),
        reviewed="12441e0b4cb0f18d08d8",
    ),
    ("tapir", "ConnectToElectricalCircuits"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("connectionsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="7b7551051f5d7aaa4dde",
    ),
    ("tapir", "ConsolidateFills"): CommandMetadata(SIZE_BASED, reviewed="33af88038acea6c2fac9"),
    ("tapir", "ConsolidateLines"): CommandMetadata(SIZE_BASED, reviewed="3caff66a564d72b01d75"),
    ("tapir", "ConvertAnalyticalLinksToNonShortest"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "links", ("ErrorItem",)),
        reviewed="7d9a3165a9e11cc83c95",
    ),
    ("tapir", "ConvertImages"): CommandMetadata(
        SIZE_BASED, positional=Positional("images", "images", ("ErrorItem",)), reviewed="3a4193570547910626f4"
    ),
    ("tapir", "ConvertRevealOffsets"): CommandMetadata(
        SIZE_BASED, positional=Positional("openings", "revealOffsets", ("ErrorItem",)), reviewed="6a9150f72c7cfd954a54"
    ),
    ("tapir", "ConvertUnitValues"): CommandMetadata(
        SIZE_BASED, positional=Positional("values", "convertedValues", ("ErrorItem",)), reviewed="e3c72b7fdba47e3aa3aa"
    ),
    ("tapir", "CopyElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "copies", ()),
        reviewed="78519a790c01bcd55abb",
    ),
    ("tapir", "CopyElementsToDatabase"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="bd068dab5f020c2cb776",
    ),
    ("tapir", "CopyFilesIntoEmbeddedLibrary"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="958dbde8d2431d2a76c6"
    ),
    ("tapir", "CopyLibraryParts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts", ("ErrorItem",)),
        reviewed="a69932818f33bdd2aa4f",
    ),
    ("tapir", "Create3DDocuments"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("documentsData", "databases", ("ErrorItem",)),
        reviewed="82c57eee92a545f34d02",
    ),
    ("tapir", "Create3DStyles"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("styles", "executionResults", ("FailedExecutionResult",)),
        reviewed="725ee3be86941da4b0c7",
    ),
    ("tapir", "CreateAddOnViewpoints"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("viewpoints", "viewpoints", ("ErrorItem",)),
        count_field="viewpoints",
        reviewed="79f8ee2a1ca8409a2e71",
    ),
    ("tapir", "CreateAnalyticalLinks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("links", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="fd34405de7fd78a67190",
    ),
    ("tapir", "CreateAnalyticalLoadCases"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadCases", "loadCaseIds", ("ErrorItem",)),
        count_field="loadCaseIds",
        reviewed="6b323e2bb2201d7d1ea3",
    ),
    ("tapir", "CreateAnalyticalLoadCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadCombinations", "loadCombinationIds", ("ErrorItem",)),
        count_field="loadCombinationIds",
        reviewed="9e03fc3876e46f3d3216",
    ),
    ("tapir", "CreateAnalyticalLoadGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadGroups", "loadGroupIds", ("ErrorItem",)),
        count_field="loadGroupIds",
        reviewed="7966899ce640b8a194a3",
    ),
    ("tapir", "CreateAnalyticalLoads"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loads", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="04cf249e63a10c2bc766",
    ),
    ("tapir", "CreateAnalyticalSupports"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("supports", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="d5442c8d5be651db5ee3",
    ),
    ("tapir", "CreateAngleDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("angleDimensionsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="3f56e9724858de49c504",
    ),
    ("tapir", "CreateArcs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("arcsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="48148cef4db4822396ee",
    ),
    ("tapir", "CreateAssociativeDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("dimensionsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="97f156d1a10084f6af6b",
    ),
    ("tapir", "CreateAssociativeDimensionsOnSection"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("dimensionsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="a74ff2be647f917a3e02",
    ),
    ("tapir", "CreateAttributeFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeFolders", "executionResults", ("FailedExecutionResult",)),
        reviewed="ea51a42116f7c97473c3",
    ),
    ("tapir", "CreateBeams"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("beamsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="49a96aca6940daff72b1",
    ),
    ("tapir", "CreateBuildingMaterials"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("buildingMaterialDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="f5a74f85da028332bd42",
    ),
    ("tapir", "CreateCameraSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("cameraSets", "elements", ("ErrorItem",)),
        reviewed="8e686f2f70fa1aee3f58",
    ),
    ("tapir", "CreateCameras"): CommandMetadata(
        HANDLE_PREFERRED, positional=Positional("cameras", "elements", ("ErrorItem",)), reviewed="e1457d4a7b3e868ceb97"
    ),
    ("tapir", "CreateChangeMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("changeMarkersData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="63350ed096b5a8138204",
    ),
    ("tapir", "CreateCircles"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("circlesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="64e07113531d59e49ad1",
    ),
    ("tapir", "CreateClassificationItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("newClassificationItems", "executionResults", ("FailedExecutionResult",)),
        outcome_lists=(OutcomeList("classificationItemIds", ("ErrorItem",)),),
        reason="classificationItemIds has the same order; an item whose children failed is an error only in executionResults.",
        reviewed="c8074dba83d1a8a9cbdc",
    ),
    ("tapir", "CreateClassificationSystems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("classificationSystemsWithItems", "executionResults", ("FailedExecutionResult",)),
        outcome_lists=(OutcomeList("classificationSystemIds", ("ErrorItem",)),),
        reason="classificationSystemIds has the same order; a system whose items failed is an error only in executionResults.",
        reviewed="7e79c9a08e66423c0fca",
    ),
    ("tapir", "CreateColumns"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("columnsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="8c9654a5e0a712742c90",
    ),
    ("tapir", "CreateComposites"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("compositeDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="0bc041472c13b9740231",
    ),
    ("tapir", "CreateCurtainWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("curtainWallsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="9853cd2ac531e9a4f66a",
    ),
    ("tapir", "CreateDesignOptionCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionCombinations", "designOptionCombinationIdsOrErrors", ("ErrorItem",)),
        count_field="designOptionCombinationIdsOrErrors",
        reviewed="f678bb9cb1b40ee2faa2",
    ),
    ("tapir", "CreateDesignOptionSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionSets", "executionResults", ("FailedExecutionResult",)),
        reviewed="f6daf46088c13f42486d",
    ),
    ("tapir", "CreateDesignOptions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptions", "designOptionIdsOrErrors", ("ErrorItem",)),
        count_field="designOptionIdsOrErrors",
        reviewed="360cad2d718a59dd822b",
    ),
    ("tapir", "CreateDetailMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("detailMarkersData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="8f076bec8f1fa2e18e9f",
    ),
    ("tapir", "CreateDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("detailsData", "databases", ("ErrorItem",)),
        reviewed="1745ca61f6e34ba3567c",
    ),
    ("tapir", "CreateDoors"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("doorsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="e5e10f5e5d8daa627cae",
    ),
    ("tapir", "CreateDrawings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("drawingsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="e91b9af7f26ec11023d2",
    ),
    ("tapir", "CreateElectricalCircuits"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalCircuitsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="dd6d347b765ec6774469",
    ),
    ("tapir", "CreateElectricalDevices"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalDevicesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="3a69a895e6e18fe12e57",
    ),
    ("tapir", "CreateElectricalPanels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalPanelsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="0fecfb51da2f3552264f",
    ),
    ("tapir", "CreateElementSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementSets", "elementSets", ("ErrorItem",)),
        count_field="elementSets",
        reviewed="ccef31683edfaf318655",
    ),
    ("tapir", "CreateElementsFromAnalyticalMembers"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("members", "elements", ("ErrorItem",)),
        reviewed="1022cb18d71163f647b1",
    ),
    ("tapir", "CreateElevations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elevationsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="9472bd740d1c7023135f",
    ),
    ("tapir", "CreateFavorite"): CommandMetadata(
        SIZE_BASED,
        reason="folder is one path, not a list of items.",
        reviewed="d671ff1d3dd4e3bb7d9c",
    ),
    ("tapir", "CreateFavoriteFolder"): CommandMetadata(SIZE_BASED, reviewed="940de8ef37fec52a496b"),
    ("tapir", "CreateFavoritesFromElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favoritesFromElements", "executionResults", ("FailedExecutionResult",)),
        reviewed="b022c70cf2a46de4a53f",
    ),
    ("tapir", "CreateFills"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("fillDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="c56d2ab80ae10f6f652e",
    ),
    ("tapir", "CreateFolderInEmbeddedLibrary"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="f39f05e3be2975bbcf8b"
    ),
    ("tapir", "CreateGraphicOverrideCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideCombinations", "graphicOverrideCombinationIds", ("ErrorItem",)),
        count_field="graphicOverrideCombinationIds",
        reviewed="4ee8769f4348fae16f3d",
    ),
    ("tapir", "CreateGraphicOverrideRuleGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("ruleGroupNames", "executionResults", ("FailedExecutionResult",)),
        reviewed="161ab0ff3bb970dcc977",
    ),
    ("tapir", "CreateGraphicOverrideRules"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRules", "graphicOverrideRuleIds", ("ErrorItem",)),
        count_field="graphicOverrideRuleIds",
        reviewed="ffca75f7a9e21cd00414",
    ),
    ("tapir", "CreateGridElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("gridElements", "elements", ("ErrorItem",)),
        summary_fields=("warnings",),
        reviewed="8b6520dbcb895dee95ef",
    ),
    ("tapir", "CreateGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementGroups", "groupGuids", ("ErrorItem",)),
        count_field="groupGuids",
        reviewed="cb1d02f00b4590d1dfff",
    ),
    ("tapir", "CreateHatches"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hatchesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="98ae04a50c43a0f0d13a",
    ),
    ("tapir", "CreateHotlinkInstances"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkInstances", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="da730e46a81ed39e5cde",
    ),
    ("tapir", "CreateHotlinkNodes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("hotlinkNodes", "hotlinkNodes", ("ErrorItem",)),
        reviewed="6f76226d477ac9727075",
    ),
    ("tapir", "CreateHotspots"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotspotsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="aac5687344ee19abcde6",
    ),
    ("tapir", "CreateInteriorElevations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("interiorElevationsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="f2367e44754adfb36d1e",
    ),
    ("tapir", "CreateIssue"): CommandMetadata(SIZE_BASED, reviewed="b76fb78a11fae9e23c64"),
    ("tapir", "CreateKeynoteFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("foldersData", "keynoteFolderIdsOrErrors", ("ErrorItem",)),
        count_field="keynoteFolderIdsOrErrors",
        reviewed="f4e483cffb4d42b615f7",
    ),
    ("tapir", "CreateKeynoteItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("itemsData", "keynoteItemIdsOrErrors", ("ErrorItem",)),
        count_field="keynoteItemIdsOrErrors",
        reviewed="475d857425b01edb1734",
    ),
    ("tapir", "CreateKeynoteLabels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("labelsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="52c9d3cb40dc12c6e404",
    ),
    ("tapir", "CreateLabels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("labelsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="608c5bafb0c049b32e0e",
    ),
    ("tapir", "CreateLamps"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("lampsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="ec35b1125426541b893a",
    ),
    ("tapir", "CreateLayerCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layerCombinationDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="04750a5dd0a54019f8e6",
    ),
    ("tapir", "CreateLayers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layerDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="51b180e1e08a52574c35",
    ),
    ("tapir", "CreateLayout"): CommandMetadata(
        SIZE_BASED, reason="A created layout can also contain a view placement error.", reviewed="b207ba2523510af2872e"
    ),
    ("tapir", "CreateLevelDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("levelDimensionsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="f3a352fc39253c0eedd1",
    ),
    ("tapir", "CreateLibraryPart"): CommandMetadata(SIZE_BASED, reviewed="6681c86af9a85fcba30c"),
    ("tapir", "CreateLibraryPartFromElements"): CommandMetadata(SIZE_BASED, reviewed="4fbfc9b5826d55c2f255"),
    ("tapir", "CreateLibraryParts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts", ("ErrorItem",)),
        reviewed="64a60c1241d8d8c6fb50",
    ),
    ("tapir", "CreateLineElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("linesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="6eabe618e36fea4d55d7",
    ),
    ("tapir", "CreateLines"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("lineDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="2fdfc3e77c4a85c9303a",
    ),
    ("tapir", "CreateMEPElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="0691ee0bf624ba2d2b4b",
    ),
    ("tapir", "CreateMEPFlexibleSegments"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("flexibleSegmentsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="79daa18003325ac30add",
    ),
    ("tapir", "CreateMEPPhysicalSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("physicalSystemsData", "physicalSystems", ("ErrorItem",)),
        count_field="physicalSystems",
        reviewed="6b9eb2a6dca90048bc52",
    ),
    ("tapir", "CreateMEPPreferenceTables"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("tables", "executionResults", ("FailedExecutionResult",)),
        reviewed="c8e80cdf6968fed4c248",
    ),
    ("tapir", "CreateMEPRoutingElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("routingElementsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="f1e8f54df46c4b1d54c7",
    ),
    ("tapir", "CreateMEPSystemGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("systemGroupsData", "systemGroups", ("ErrorItem",)),
        count_field="systemGroups",
        reviewed="fd4f8da8a6f5dedb3d87",
    ),
    ("tapir", "CreateMEPSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("mepSystemDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="08d1c382b1870dee21a1",
    ),
    ("tapir", "CreateMEPTakeOffs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("takeOffsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="93cb4dd1dcfd4b69e93d",
    ),
    ("tapir", "CreateMeshes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("meshesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="d57b7d288f5c5aed99d9",
    ),
    ("tapir", "CreateMorphs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("morphsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="fa78778bd393d85b2f61",
    ),
    ("tapir", "CreateObjects"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("objectsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="722ac22d6bc06d8d59e6",
    ),
    ("tapir", "CreateOpenings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="e43922f72305a8b45c25",
    ),
    ("tapir", "CreatePenTables"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("penTableDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="f663303b98d1a1a7085f",
    ),
    ("tapir", "CreatePictures"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("picturesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="c8382570d8264608cf63",
    ),
    ("tapir", "CreatePolylines"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("polylinesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="66c6cf9f66b6205cb2c7",
    ),
    ("tapir", "CreateProfiles"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("profileDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="9d2c282725e3442aea0d",
    ),
    ("tapir", "CreateProjectInfoFields"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("projectInfoFields", "fields", ("ErrorItem",)),
        reviewed="38f7703a40c6b7a5a593",
    ),
    ("tapir", "CreateProjectInfoGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoGroups", "projectInfoGroupIdsOrErrors", ("ErrorItem",)),
        count_field="projectInfoGroupIdsOrErrors",
        reviewed="cbc4f28560a9458e4c6a",
    ),
    ("tapir", "CreatePropertyDefinitions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyDefinitions", "propertyIds", ("ErrorItem",)),
        count_field="propertyIds",
        reviewed="3c668bcbf52a3eced5e5",
    ),
    ("tapir", "CreatePropertyGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyGroups", "propertyGroupIds", ()),
        count_field="propertyGroupIds",
        reviewed="1c2e3abd1cb677756d12",
    ),
    ("tapir", "CreateRadialDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("radialDimensionsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="9d63e2d47f462ca0e5aa",
    ),
    ("tapir", "CreateRailings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("railingsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="6c7aea46bfdd898d5da7",
    ),
    ("tapir", "CreateRailingsFromPolyline"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("railingsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="7da367d1319447fdff80",
    ),
    ("tapir", "CreateRoofs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("roofsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="606e75148fb28355b9c4",
    ),
    ("tapir", "CreateSections"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("sectionsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="086509d79691a328e455",
    ),
    ("tapir", "CreateShells"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("shellsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="eebd4fe2d9f4d6e2d845",
    ),
    ("tapir", "CreateSkylights"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("skylightsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="93ca8cbb21c19070b7e4",
    ),
    ("tapir", "CreateSlabs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("slabsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="d7311f64a9ffa220a41e",
    ),
    ("tapir", "CreateSolidElementLinks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("solidLinks", "executionResults", ("FailedExecutionResult",)),
        reviewed="aceeec0a0fd80433d50c",
    ),
    ("tapir", "CreateSolidOperations"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("operations", "results", ("ErrorItem",)),
        reviewed="76b9e52ccc7c85fb2b60",
    ),
    ("tapir", "CreateSplines"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("splinesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="ed2d3021c479f0050cbe",
    ),
    ("tapir", "CreateStairs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("stairsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="ca08739af37d99eef1d0",
    ),
    ("tapir", "CreateSurfaces"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("surfaceDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="15b59b9ff630adc5c51d",
    ),
    ("tapir", "CreateTexts"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("textsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="58d267a0bbc2ee3b5cfa",
    ),
    ("tapir", "CreateViewsInViewMap"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("viewsData", "navigatorItems", ("ErrorItem",)),
        count_field="navigatorItems",
        reviewed="5ac3b0d00406265b35fe",
    ),
    ("tapir", "CreateWallThicknessDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("dimensionsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="97d8815fff1771d004b8",
    ),
    ("tapir", "CreateWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("wallsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="907cd7e08e6700098ef0",
    ),
    ("tapir", "CreateWindows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("windowsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="5f9bdbb34dfff1268e90",
    ),
    ("tapir", "CreateWorksheetMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("worksheetMarkersData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="a29721651a6f79561a93",
    ),
    ("tapir", "CreateWorksheets"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("worksheetsData", "databases", ("ErrorItem",)),
        reviewed="290e900f57e8b3725f67",
    ),
    ("tapir", "CreateZoneCategories"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("zoneCategoryDataArray", "attributeIds", ("ErrorItem",)),
        count_field="attributeIds",
        reviewed="ad3ea7107547aee2ef51",
    ),
    ("tapir", "CreateZones"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("zonesData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="bf1e275b2b2bdf8e24bb",
    ),
    ("tapir", "DeactivateDesignOptionsInCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("deactivatedDesignOptionsInCombinations", "executionResults", ("FailedExecutionResult",)),
        reviewed="402fed3bd273fa175380",
    ),
    ("tapir", "DeleteAnalyticalLoadCases"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadCaseIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="83b67d3eac46ccddda09",
    ),
    ("tapir", "DeleteAnalyticalLoadCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadCombinationIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="6a723fb7b5b06b47a21e",
    ),
    ("tapir", "DeleteAnalyticalLoadGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadGroupIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="f61641ee474f14b9c519",
    ),
    ("tapir", "DeleteAndReplaceAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributes", "attributes", ("ErrorItem",)),
        summary_fields=("dryRun",),
        reviewed="d6b05b5b4e868621c1ed",
    ),
    ("tapir", "DeleteAttributeFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeFolders", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="5a203a76f80cf5f70c85",
    ),
    ("tapir", "DeleteAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributesToDelete", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="744d69b4bb9b19a460f2",
    ),
    ("tapir", "DeleteClassificationItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationItemIds", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="5f33d5a117bb2a80f0f6",
    ),
    ("tapir", "DeleteClassificationSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationSystemIds", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="738609b1022df7d613b7",
    ),
    ("tapir", "DeleteDesignOptionCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionCombinations", "executionResults", ("FailedExecutionResult",)),
        reviewed="0d14b86d708a29f3bd6e",
    ),
    ("tapir", "DeleteDesignOptionSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionSets", "executionResults", ("FailedExecutionResult",)),
        reviewed="fc9422b6a9effa7ea8e8",
    ),
    ("tapir", "DeleteDesignOptions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptions", "executionResults", ("FailedExecutionResult",)),
        reviewed="d8cfe746f42ce89d08ad",
    ),
    ("tapir", "DeleteElectricalCircuits"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalCircuits", "executionResults", ("FailedExecutionResult",)),
        reviewed="95c99d132826629b27c0",
    ),
    ("tapir", "DeleteElementSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementSets", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="cc2835624e3c03f94114",
    ),
    ("tapir", "DeleteElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="381c3df9d0e299bd3e93",
    ),
    ("tapir", "DeleteEmbeddedLibraryItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("embeddedLibraryItems", "executionResults", ("FailedExecutionResult",)),
        reviewed="9b5fec27444bec2fe792",
    ),
    ("tapir", "DeleteFavoriteFolder"): CommandMetadata(SIZE_BASED, reviewed="9bc61c6d3428032cf36d"),
    ("tapir", "DeleteFavorites"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favorites", "executionResults", ("FailedExecutionResult",)),
        reviewed="20ce8ed8d55559328c3e",
    ),
    ("tapir", "DeleteFavoritesWithManager"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favorites", "executionResults", ("FailedExecutionResult",)),
        reviewed="0bc6a1781c6c831cd937",
    ),
    ("tapir", "DeleteGhostRecords"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("databases", "executionResults", ("FailedExecutionResult",)),
        reviewed="f151284b28210bda4a09",
    ),
    ("tapir", "DeleteGraphicOverrideCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideCombinationIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="25ad48bcb36eb70d9003",
    ),
    ("tapir", "DeleteGraphicOverrideRuleGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("ruleGroupNames", "executionResults", ("FailedExecutionResult",)),
        reviewed="4ecbfc2854cc490d0500",
    ),
    ("tapir", "DeleteGraphicOverrideRules"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRuleIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="4eb53ec3190e93045f14",
    ),
    ("tapir", "DeleteHotlinkNodes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkNodes", "executionResults", ("FailedExecutionResult",)),
        reviewed="c929128aae029b78ae0a",
    ),
    ("tapir", "DeleteIssue"): CommandMetadata(SIZE_BASED, summary_fields=("dryRun",), reviewed="5e21ca1e813f2f6664fc"),
    ("tapir", "DeleteKeynoteFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("keynoteFolderIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="7b7c5d9ab82d011f494f",
    ),
    ("tapir", "DeleteKeynoteItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("keynoteItemIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="9341cff7e4986586118b",
    ),
    ("tapir", "DeleteMEPPhysicalSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("physicalSystems", "executionResults", ("FailedExecutionResult",)),
        reviewed="a0463a36b45d02e885d6",
    ),
    ("tapir", "DeleteMEPPreferenceTableRows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("keys", "executionResults", ("FailedExecutionResult",)),
        reviewed="7eb11c4573292cf31f09",
    ),
    ("tapir", "DeleteModulData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("names", "executionResults", ("FailedExecutionResult",)),
        reviewed="6c3c94342ca2dcbdc864",
    ),
    ("tapir", "DeleteNavigatorItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="47a958d5f1a6b82ef3d9",
    ),
    ("tapir", "DeleteProjectData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("names", "executionResults", ("FailedExecutionResult",)),
        reviewed="f157d402b072363e4de9",
    ),
    ("tapir", "DeleteProjectInfoFields"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults", ("FailedExecutionResult",)),),
        reason="Two input lists answered in one list: projectInfoIds first, then projectInfoFieldIds.",
        reviewed="299348b578c71e486d63",
    ),
    ("tapir", "DeleteProjectInfoGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoGroups", "executionResults", ("FailedExecutionResult",)),
        reviewed="58426712142dba4a5585",
    ),
    ("tapir", "DeletePropertyDefinitions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyIds", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="db9b7cb7b0c2693b9c96",
    ),
    ("tapir", "DeletePropertyGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyGroupIds", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="4a9f4afa4f3e9f845543",
    ),
    ("tapir", "DeleteSelectedElements"): CommandMetadata(
        HANDLE_PREFERRED,
        count_field="elements",
        summary_fields=("dryRun", "success", "error", "wouldDelete"),
        inline_if_true="dryRun",
        reviewed="11f2d1a44612515161d3",
    ),
    ("tapir", "DeleteStory"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error", "dryRun"), reviewed="7cb9d56f8436bfe46839"
    ),
    ("tapir", "DeleteUserDataOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeIds", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="e313a59bc05197861c68",
    ),
    ("tapir", "DeleteUserDataOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="efbe4f10c1a3bd94c75a",
    ),
    ("tapir", "DeselectAll"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="65a0766daf4bf48a2291"
    ),
    ("tapir", "DetachElementsFromIssue"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="235b48be234a01e4067a"
    ),
    ("tapir", "DistributeElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="db904f4f7cf73d239812",
    ),
    ("tapir", "DuplicateAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributes", "attributeIds", ("ErrorItem",)),
        reviewed="85c275d827677dddd5ba",
    ),
    ("tapir", "DuplicateDesignOptionCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionCombinations", "designOptionCombinationIdsOrErrors", ("ErrorItem",)),
        count_field="designOptionCombinationIdsOrErrors",
        reviewed="26ee3e139ade370fa18b",
    ),
    ("tapir", "EditHierarchicalElement"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="b3b098329c35ef0a7cc8"
    ),
    ("tapir", "ElevateElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithElevations", "executionResults", ("FailedExecutionResult",)),
        reviewed="9c40d436d76ffa8c7567",
    ),
    ("tapir", "ExecuteCommands"): CommandMetadata(
        SIZE_BASED,
        summary_fields=("success", "rolledBack", "dryRun"),
        reason="results stops at the failing command, so it does not align with commands; each response has its own command's shape.",
        reviewed="8a024582f2f8a9a56c74",
    ),
    ("tapir", "ExportFavorites"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="24081a27b4fb406c829a"
    ),
    ("tapir", "ExportIssuesToBCF"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="fc6cfe4a1054fcdfa757"
    ),
    ("tapir", "FilterElements"): CommandMetadata(
        HANDLE_PREFERRED, count_field="elements", reason="Returns a matching subset.", reviewed="668c232163a3a35d7e2b"
    ),
    ("tapir", "FindDimensionStandard"): CommandMetadata(SIZE_BASED, reviewed="6e246370d4759add5fc8"),
    ("tapir", "FindLibraryParts"): CommandMetadata(SIZE_BASED, reviewed="5599a144ee3a622fc9a7"),
    ("tapir", "FindModelViewOption"): CommandMetadata(SIZE_BASED, reviewed="10b7c5e5d0409fecb405"),
    ("tapir", "FinishHierarchicalEditing"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="98daf153739b43a60eca"
    ),
    ("tapir", "FitInWindow"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="818ef59149d0a568b194"
    ),
    ("tapir", "Get2DBoundingBoxes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "boundingBoxes2D", ("ErrorItem",)),
        reviewed="726c08e45b5ab1140e82",
    ),
    ("tapir", "Get3DBoundingBoxes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "boundingBoxes3D", ("ErrorItem",)),
        reviewed="d22d68d08bfa3f446aca",
    ),
    ("tapir", "Get3DCutPlanes"): CommandMetadata(SIZE_BASED, reviewed="741574ce15773eba5da3"),
    ("tapir", "Get3DCutawayStatus"): CommandMetadata(SIZE_BASED, reviewed="8fa8b88ded671fffa582"),
    ("tapir", "Get3DDocumentSettings"): CommandMetadata(SIZE_BASED, reviewed="8244aa4a50a4c6f9305d"),
    ("tapir", "Get3DFilterAndCutSettings"): CommandMetadata(SIZE_BASED, reviewed="7bfb517299ae9e7cbd20"),
    ("tapir", "Get3DGeometryOfElements"): CommandMetadata(
        SIZE_BASED, positional=Positional("elements", "geometries3D", ("ErrorItem",)), reviewed="0e34453e6759df6a5447"
    ),
    ("tapir", "Get3DModelCounts"): CommandMetadata(
        SIZE_BASED, outcome_lists=(OutcomeList("counts", ("ErrorItem",)),), reviewed="e1879be2606f7d9e8711"
    ),
    ("tapir", "Get3DProjectionSettings"): CommandMetadata(SIZE_BASED, reviewed="4acea6ee7ee1b0a97319"),
    ("tapir", "Get3DStyleDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("names", "styles", ("ErrorItem",)),
        reviewed="601581cb42a536b8bf84",
    ),
    ("tapir", "Get3DStyles"): CommandMetadata(SIZE_BASED, reviewed="7a855817eb68f41d2f20"),
    ("tapir", "Get3DWindowSettings"): CommandMetadata(SIZE_BASED, reviewed="8abb5c2b86b15e1af7f7"),
    ("tapir", "GetActiveGraphicalOverrideCombination"): CommandMetadata(SIZE_BASED, reviewed="8404ae95987f05f1634d"),
    ("tapir", "GetAddOnVersion"): CommandMetadata(SIZE_BASED, reviewed="d185d4da744ecb4effed"),
    ("tapir", "GetAddOnViewpointChildren"): CommandMetadata(
        HANDLE_PREFERRED, count_field="viewpointIds", reviewed="f4743be3e7addc565491"
    ),
    ("tapir", "GetAddOnViewpointRoots"): CommandMetadata(
        HANDLE_PREFERRED, count_field="viewpointIds", reviewed="49343ca957ef161af6f3"
    ),
    ("tapir", "GetAddOnViewpoints"): CommandMetadata(
        SIZE_BASED, positional=Positional("viewpointIds", "viewpoints", ("ErrorItem",)), reviewed="b75f1747774a4f232b6b"
    ),
    ("tapir", "GetAllAutoTextKeys"): CommandMetadata(SIZE_BASED, reviewed="ea03087acfeec80b36f3"),
    ("tapir", "GetAllElements"): CommandMetadata(
        HANDLE_PREFERRED,
        count_field="elements",
        summary_fields=("error",),
        outcome_lists=(OutcomeList("executionResultForDatabases", ("FailedExecutionResult",), "database"),),
        reason="One entry per searched database; the elements in it are what the search found.",
        reviewed="57aee3abcad69cc22d36",
    ),
    ("tapir", "GetAllElementsOfGroups"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("groups", "elementsOfGroups", ("ErrorItem",)),
        reviewed="94fdb02043ac9faa4989",
    ),
    ("tapir", "GetAllFavorites"): CommandMetadata(SIZE_BASED, reviewed="f9a68a131866da9a4d98"),
    ("tapir", "GetAllProperties"): CommandMetadata(
        SIZE_BASED,
        reason="The input lists filter the project's properties.",
        reviewed="8eb44d5fab6e35a94acb",
    ),
    ("tapir", "GetAnalyticalLinks"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "links", ("ErrorItem",)),
        reviewed="15efb5146a58d709a54b",
    ),
    ("tapir", "GetAnalyticalLoadCases"): CommandMetadata(
        SIZE_BASED, outcome_lists=(OutcomeList("loadCases", ("ErrorItem",)),), reviewed="4fd0f151c9f34ea6cba7"
    ),
    ("tapir", "GetAnalyticalLoadCombinations"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("loadCombinationIds", "loadCombinations", ("ErrorItem",)),
        reviewed="83a28793e5338ee7a24c",
    ),
    ("tapir", "GetAnalyticalLoadGroups"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("loadGroupIds", "loadGroups", ("ErrorItem",)),
        reviewed="073bbafbec6c539a6223",
    ),
    ("tapir", "GetAnalyticalLoads"): CommandMetadata(
        SIZE_BASED, positional=Positional("elements", "loads", ("ErrorItem",)), reviewed="84d826e3982be24515b6"
    ),
    ("tapir", "GetAnalyticalMemberDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "analyticalMembers", ("ErrorItem",)),
        reviewed="2949e52260876c948b70",
    ),
    ("tapir", "GetAnalyticalMemberPartGeometries"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("memberPartRefs", "geometries", ("ErrorItem",)),
        reviewed="66b0a59921846919cef9",
    ),
    ("tapir", "GetAnalyticalMemberTypesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "memberTypesOfElements", ("ErrorItem",)),
        reviewed="038f6890b3de54752881",
    ),
    ("tapir", "GetAnalyticalMembers"): CommandMetadata(SIZE_BASED, reviewed="ee9b44f9758946db5e38"),
    ("tapir", "GetAnalyticalModel"): CommandMetadata(SIZE_BASED, reviewed="43daf0b77532fcdae9f7"),
    ("tapir", "GetAnalyticalModelCheckTypeId"): CommandMetadata(SIZE_BASED, reviewed="0d0393ec2924036ce3f5"),
    ("tapir", "GetAnalyticalModelVariation"): CommandMetadata(SIZE_BASED, reviewed="f2f4829385816560f424"),
    ("tapir", "GetAnalyticalReleases"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "releases", ("ErrorItem",)),
        reviewed="a015f4a134981dfd44e9",
    ),
    ("tapir", "GetAnalyticalSupports"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "supports", ("ErrorItem",)),
        reviewed="c24e2b8909458a69844e",
    ),
    ("tapir", "GetAnalyticalVisibilitySettings"): CommandMetadata(SIZE_BASED, reviewed="0b6fb420903267baa579"),
    ("tapir", "GetArcFromUser"): CommandMetadata(SIZE_BASED, reviewed="036bdb10cd47534a3801"),
    ("tapir", "GetArchicadLicenseInfo"): CommandMetadata(SIZE_BASED, reviewed="0710b6f007965eabbd6a"),
    ("tapir", "GetArchicadLocation"): CommandMetadata(SIZE_BASED, reviewed="08281faa68b278ae36ce"),
    ("tapir", "GetArchicadReleaseInfo"): CommandMetadata(SIZE_BASED, reviewed="74e215c4234dc12839c6"),
    ("tapir", "GetArchicadVisibility"): CommandMetadata(SIZE_BASED, reviewed="4a2ffdd85ae771d8236a"),
    ("tapir", "GetAttributeIndexes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeTypes", "attributeIndexes", ("ErrorItem",)),
        reviewed="ca7b4d152809f1f2f6d5",
    ),
    ("tapir", "GetAttributesByType"): CommandMetadata(SIZE_BASED, reviewed="f590fd34abdc611bd729"),
    ("tapir", "GetAttributesFromProject"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeTypes", "attributesByType", ("ErrorItem",)),
        reviewed="83782fb1aca058384afb",
    ),
    ("tapir", "GetAutoGroupMode"): CommandMetadata(SIZE_BASED, reviewed="1a32d2ceeb2ef3e75230"),
    ("tapir", "GetAutoIntersect"): CommandMetadata(SIZE_BASED, reviewed="68dc1c029a7f8f20cc40"),
    ("tapir", "GetAutoTextKeys"): CommandMetadata(SIZE_BASED, reviewed="6c7e240fee822d9f36f2"),
    ("tapir", "GetAutoTextName"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("keys", "autoTextNames", ("ErrorItem",)),
        reviewed="a65d5af922a197096e43",
    ),
    ("tapir", "GetAvailableLibraryParts"): CommandMetadata(SIZE_BASED, reviewed="0d390721fca4c761707e"),
    ("tapir", "GetBodyMaterialsOfElements"): CommandMetadata(
        SIZE_BASED, positional=Positional("elements", "bodyMaterials", ("ErrorItem",)), reviewed="64cb6f76fae496c4feac"
    ),
    ("tapir", "GetBuildingMaterialPhysicalProperties"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "properties", ()),
        reviewed="2abdab4eb205c73243c2",
    ),
    ("tapir", "GetBuildingMaterials"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "buildingMaterials", ("ErrorItem",)),
        reviewed="78a5f92a066b5e9347f4",
    ),
    ("tapir", "GetCalculatedParametersOfCurtainWallSubElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "calculatedParametersOfElements", ("ErrorItem",)),
        reviewed="c1e402e08af148fac06b",
    ),
    ("tapir", "GetCalculationUnits"): CommandMetadata(SIZE_BASED, reviewed="479949bf332e7c54e0b8"),
    ("tapir", "GetCameras"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("cameraSets", "cameraSets", ()),
        reason="Answers the requested sets in order; an invalid set fails the whole call. Omitted sets list the project.",
        reviewed="d12df675e9580c23aa6a",
    ),
    ("tapir", "GetCategoryValuesOfDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementTypes", "categoryValuesOfDefaults", ("ErrorItem",)),
        reviewed="3d83a9ee7afa0c59d49e",
    ),
    ("tapir", "GetCategoryValuesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "categoryValuesOfElements", ("ErrorItem",)),
        reviewed="f204acd81d12bae76013",
    ),
    ("tapir", "GetClassificationItemParents"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("classificationItemIds", "classificationItemParents", ("ErrorItem",)),
        reviewed="4d95a6b0575b93319290",
    ),
    ("tapir", "GetClassificationItemVisibility"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("targets", "classificationItemVisibilities", ("ErrorItem",)),
        reviewed="8cedd6def12f46407de4",
    ),
    ("tapir", "GetClassificationsOfAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "attributeClassifications", ("ErrorItem",)),
        reviewed="10110f098ef78432f70d",
    ),
    ("tapir", "GetClassificationsOfElementDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementTypes", "elementDefaultClassifications", ("ErrorItem",)),
        reviewed="0f1aeb50a89a2548af49",
    ),
    ("tapir", "GetClassificationsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementClassifications", ("ErrorItem",)),
        reason="Classification systems form an independent column axis.",
        reviewed="bbd50d85f374ddb5476b",
    ),
    ("tapir", "GetClassificationsOfToolDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementTypes", "classificationsOfToolDefaults", ("ErrorItem",)),
        reviewed="73d6ca6c27048b9e9420",
    ),
    ("tapir", "GetCollisions"): CommandMetadata(
        SIZE_BASED,
        reason="Returns the colliding pairs of two element groups.",
        reviewed="6d00b6c380ea310f2eee",
    ),
    ("tapir", "GetCommentsFromIssue"): CommandMetadata(SIZE_BASED, reviewed="3ff670c4960635a32b2d"),
    ("tapir", "GetConnectedElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "connectedElements", ()),
        reviewed="cc03a26242fd410d215e",
    ),
    ("tapir", "GetContainingDatabases"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "databases", ("ErrorItem",)),
        reviewed="c809c4aeb76d0db60268",
    ),
    ("tapir", "GetCoordinateOrigins"): CommandMetadata(SIZE_BASED, reviewed="1b16e3dc717d59530978"),
    ("tapir", "GetCurrentAnalyticalModel"): CommandMetadata(SIZE_BASED, reviewed="a528cbe074e1c0e2cb20"),
    ("tapir", "GetCurrentLayerCombination"): CommandMetadata(SIZE_BASED, reviewed="d84b80d8bb343be85df2"),
    ("tapir", "GetCurrentPenTable"): CommandMetadata(SIZE_BASED, reviewed="99a69ef09af564d48212"),
    ("tapir", "GetCurrentRevisionChangesOfLayouts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("layoutDatabaseIds", "currentRevisionChangesOfLayouts", ("ErrorItem",)),
        reviewed="903b435542a2a1e17b73",
    ),
    ("tapir", "GetCurrentTool"): CommandMetadata(SIZE_BASED, reviewed="493cd857ff93daa81a10"),
    ("tapir", "GetCurrentViewImage"): CommandMetadata(SIZE_BASED, reviewed="2719868fa5ea8d0383a0"),
    ("tapir", "GetCurrentWindowDrawingScale"): CommandMetadata(SIZE_BASED, reviewed="f3b57a1e2c4d002e3415"),
    ("tapir", "GetCurrentWindowType"): CommandMetadata(SIZE_BASED, reviewed="bc35b5f49561ddb8ba85"),
    ("tapir", "GetCurtainWallAbsoluteBottoms"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "absoluteBottoms", ("ErrorItem",)),
        reviewed="eacc0a4544292bf0dfe7",
    ),
    ("tapir", "GetCustomCurveMemberStretch"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "stretches", ("ErrorItem",)),
        reviewed="826292034b175e316cdd",
    ),
    ("tapir", "GetCutPolygonsOfElements"): CommandMetadata(
        SIZE_BASED, positional=Positional("elements", "cutPolygons", ("ErrorItem",)), reviewed="12ce14665c625d3d2ff7"
    ),
    ("tapir", "GetDatabaseIdFromNavigatorItemId"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIds", "databases", ()),
        count_field="databases",
        reviewed="4687ca8960ab57a21d0b",
    ),
    ("tapir", "GetDatabases"): CommandMetadata(
        SIZE_BASED,
        reason="types filters the project's databases.",
        reviewed="6edf2bf0e9cffbbbfd73",
    ),
    ("tapir", "GetDefaultDesignOption"): CommandMetadata(SIZE_BASED, reviewed="01c110387db1c701cdda"),
    ("tapir", "GetDescriptorsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "descriptorsOfElements", ("ErrorItem",)),
        reviewed="380c324daeaf13404916",
    ),
    ("tapir", "GetDesignOptionCombinationOfViews"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "designOptionCombinationOfViews", ("ErrorItem",)),
        reviewed="9ed1968ffa905358545f",
    ),
    ("tapir", "GetDesignOptionCombinations"): CommandMetadata(SIZE_BASED, reviewed="65dc22ff5a0c907e6388"),
    ("tapir", "GetDesignOptionForElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "designOptionForElements", ()),
        reviewed="4baf40b10283226e540a",
    ),
    ("tapir", "GetDesignOptionSets"): CommandMetadata(SIZE_BASED, reviewed="d7140c3f4421f9536522"),
    ("tapir", "GetDesignOptions"): CommandMetadata(SIZE_BASED, reviewed="ffe3dde0dc22dd4200b9"),
    ("tapir", "GetDetailsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional(
            "elements",
            "detailsOfElements",
            ("ErrorItem",),
            partial_output_types=("DetailsOfElement",),
        ),
        reason="The pinned client documents ordered errors with supplied elements; omitted elements search the project.",
        reviewed="248fc32bd9126446f246",
    ),
    ("tapir", "GetDialogAutoClose"): CommandMetadata(SIZE_BASED, reviewed="b0f619c64a805104e6e1"),
    ("tapir", "GetDimensionData"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "dimensionsData", ("ErrorItem",)),
        reviewed="c7578f45e8bbb10d77f1",
    ),
    ("tapir", "GetDimensionStandards"): CommandMetadata(SIZE_BASED, reviewed="1b1cff71f54a46cec452"),
    ("tapir", "GetDocumentFrom3DDefaults"): CommandMetadata(SIZE_BASED, reviewed="5a860b7fd15caf498a89"),
    ("tapir", "GetDocumentRevisions"): CommandMetadata(SIZE_BASED, reviewed="52f1a44e3ebfad0a96d1"),
    ("tapir", "GetDrawingContentBoxes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "contentBoxes", ("ErrorItem",)),
        reviewed="2cc5a8c921592c89c3ad",
    ),
    ("tapir", "GetDrawingNumberingGridLines"): CommandMetadata(SIZE_BASED, reviewed="cb0931a40aecc6d5c1de"),
    ("tapir", "GetDrawingPrimitivesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "drawingPrimitivesOfElements", ("ErrorItem",)),
        reviewed="08e80b8c4f076a82f2b8",
    ),
    ("tapir", "GetEditModeState"): CommandMetadata(SIZE_BASED, reviewed="83a4836a1c6f677d458c"),
    ("tapir", "GetElectricalCircuits"): CommandMetadata(
        SIZE_BASED,
        outcome_lists=(OutcomeList("electricalCircuits", ("ErrorItem",)),),
        reason="The given circuits first, then every circuit of the given panels.",
        reviewed="208e73fa95cd5326fdc9",
    ),
    ("tapir", "GetElectricalDevices"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "electricalDevices", ("ErrorItem",)),
        reviewed="8ff5f580e1d66adc9e65",
    ),
    ("tapir", "GetElectricalPanels"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "electricalPanels", ("ErrorItem",)),
        reviewed="7145877c6103d5300800",
    ),
    ("tapir", "GetElectricalProjectSettings"): CommandMetadata(SIZE_BASED, reviewed="d645dc1bae598a886378"),
    ("tapir", "GetElementAtCoordinate"): CommandMetadata(SIZE_BASED, reviewed="043b514bcfcc3f0a28a6"),
    ("tapir", "GetElementCategories"): CommandMetadata(SIZE_BASED, reviewed="940a4952aa649690635b"),
    ("tapir", "GetElementChangesSince"): CommandMetadata(SIZE_BASED, reviewed="f39163acfc1924a98cb1"),
    ("tapir", "GetElementConnections"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reason="Execution results align to elements; connections are an independent set of element pairs.",
        reviewed="1331f899e945b1c8e579",
    ),
    ("tapir", "GetElementFieldDefinitions"): CommandMetadata(SIZE_BASED, reviewed="6094137e7c4e84f14298"),
    ("tapir", "GetElementFields"): CommandMetadata(
        SIZE_BASED, positional=Positional("elements", "elementFields", ("ErrorItem",)), reviewed="da6f305cdd486feff28d"
    ),
    ("tapir", "GetElementFromUser"): CommandMetadata(SIZE_BASED, reviewed="646690e3b20456f55b11"),
    ("tapir", "GetElementPreviewImage"): CommandMetadata(SIZE_BASED, reviewed="88a079f65264ee90e7f8"),
    ("tapir", "GetElementSetData"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementSets", "elementSets", ("ErrorItem",)),
        reviewed="efe5984eba79158e885a",
    ),
    ("tapir", "GetElementSetsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementSetsOfElements", ("ErrorItem",)),
        reviewed="7b7d90af7b0861a5838c",
    ),
    ("tapir", "GetElementTable"): CommandMetadata(
        SIZE_BASED,
        summary_fields=("totalRowCount", "nextOffset"),
        outcome_lists=(OutcomeList("executionResultForDatabases", ("FailedExecutionResult",), unit="database"),),
        reason="Rows follow the selection the command makes, not an input list; offset and nextOffset page upstream.",
        reviewed="93b929ed1ac6b7ffaef4",
    ),
    ("tapir", "GetElementTrims"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementTrims", ("ErrorItem",)),
        reviewed="3cccb5d24145a0cebe4d",
    ),
    ("tapir", "GetElementTypeNames"): CommandMetadata(
        SIZE_BASED, positional=Positional("elementTypes", "names", ("ErrorItem",)), reviewed="8b631cd66b464e64fb80"
    ),
    ("tapir", "GetElementUserData"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementUserData", ("ErrorItem",)),
        reviewed="067694d815d3647a34ce",
    ),
    ("tapir", "GetElementsAttachedToIssue"): CommandMetadata(
        HANDLE_PREFERRED, count_field="elements", reviewed="063948abea90db196c42"
    ),
    ("tapir", "GetElementsByCriteria"): CommandMetadata(
        HANDLE_PREFERRED,
        count_field="elements",
        summary_fields=("count",),
        outcome_lists=(OutcomeList("executionResultForDatabases", ("FailedExecutionResult",), unit="database"),),
        reason="The count-only response is informative inline.",
        reviewed="eac40845e5f2d3bdbdf1",
    ),
    ("tapir", "GetElementsByIFCIds"): CommandMetadata(
        SIZE_BASED,
        count_field="elementsByIFCIds",
        reason="An IFC identifier can map to a collection of elements.",
        reviewed="c4b5646faebad59997f8",
    ),
    ("tapir", "GetElementsInCreationOrder"): CommandMetadata(
        HANDLE_PREFERRED,
        count_field="elements",
        outcome_lists=(OutcomeList("executionResultForDatabases", ("FailedExecutionResult",), unit="database"),),
        summary_fields=("error",),
        reason="Archicad determines the returned order.",
        reviewed="dc77baa27f728abeb841",
    ),
    ("tapir", "GetElementsInDrawOrder"): CommandMetadata(
        HANDLE_PREFERRED,
        count_field="elements",
        outcome_lists=(OutcomeList("executionResultForDatabases", ("FailedExecutionResult",), unit="database"),),
        summary_fields=("error",),
        reason="Archicad determines the returned order.",
        reviewed="15f847535e74589b43eb",
    ),
    ("tapir", "GetElementsOfDesignOptions"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("designOptions", "elementsOfDesignOptions", ("ErrorItem",)),
        reviewed="c4f1004c219c80722240",
    ),
    ("tapir", "GetElementsOfGroups"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("groups", "elementsOfGroups", ("ErrorItem",)),
        reviewed="3577d7d9fe5bff0cdc41",
    ),
    ("tapir", "GetExportTolerance"): CommandMetadata(SIZE_BASED, reviewed="bc83884034244106fc86"),
    ("tapir", "GetFavoriteContents"): CommandMetadata(
        SIZE_BASED,
        outcome_lists=(OutcomeList("favorites", ("ErrorItem",)),),
        reason="folderPath is one path; the results are the contents of that folder.",
        reviewed="85eb8bf27160edbf6206",
    ),
    ("tapir", "GetFavoriteDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("favorites", "favoriteDefaults", ("ErrorItem",)),
        reviewed="39129e807319a3965b99",
    ),
    ("tapir", "GetFavoriteDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("favorites", "favoriteDetails", ("ErrorItem",)),
        reviewed="70db0eee080ef1d9e12b",
    ),
    ("tapir", "GetFavoriteFolders"): CommandMetadata(SIZE_BASED, reviewed="3b2b95d974f0cda19c05"),
    ("tapir", "GetFavoritePreviewImage"): CommandMetadata(SIZE_BASED, reviewed="ef082fd2603a820f4d8b"),
    ("tapir", "GetFavoriteSettings"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("favorites", "favoriteSettings", ("ErrorItem",)),
        reviewed="0767393917c1900f1bbe",
    ),
    ("tapir", "GetFavoritesByType"): CommandMetadata(SIZE_BASED, reviewed="c7da8d8d59151cd0bc15"),
    ("tapir", "GetFieldsOfElementDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementTypes", "fieldsOfElementDefaults", ("ErrorItem",)),
        reviewed="184172abf4d3b1e786a4",
    ),
    ("tapir", "GetFills"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "fills", ("ErrorItem",)),
        reviewed="ccb85866f9421eef3b05",
    ),
    ("tapir", "GetFontsByName"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("fontNames", "fonts", ("ErrorItem",)),
        reviewed="84be7c592c135cc0ad34",
    ),
    ("tapir", "GetGDLDate"): CommandMetadata(SIZE_BASED, reviewed="85b782c108c3dc4dc364"),
    ("tapir", "GetGDLParametersOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "gdlParametersOfElements", ()),
        reviewed="db81977c4f6cee9826ad",
    ),
    ("tapir", "GetGDLParametersOfLibraryParts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "gdlParametersOfLibraryParts", ("ErrorItem",)),
        reviewed="cdbd42e9e4a562c8c8f6",
    ),
    ("tapir", "GetGDLUserGlobals"): CommandMetadata(SIZE_BASED, reviewed="94f69602b14045aa244d"),
    ("tapir", "GetGeoLocation"): CommandMetadata(SIZE_BASED, reviewed="54aee274211b4effd14c"),
    ("tapir", "GetGhostStorySettings"): CommandMetadata(SIZE_BASED, reviewed="cd61e6536b19dc627536"),
    ("tapir", "GetGraphicOverrideCombinations"): CommandMetadata(SIZE_BASED, reviewed="a3ca8b8aa03f6cc798c5"),
    ("tapir", "GetGraphicOverrideRuleGroups"): CommandMetadata(SIZE_BASED, reviewed="726780f6766483975b50"),
    ("tapir", "GetGraphicOverrideRules"): CommandMetadata(SIZE_BASED, reviewed="913766797645ddf0c2c5"),
    ("tapir", "GetGraphicOverrideRulesByName"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("graphicOverrideRules", "graphicOverrideRules", ("ErrorItem",)),
        reviewed="b7c180ac3ec76a53ae3b",
    ),
    ("tapir", "GetGraphicalOverrideStyleOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "styles", ("ErrorItem",)),
        reviewed="726fff3c75e08833f824",
    ),
    ("tapir", "GetGridElementDefaults"): CommandMetadata(SIZE_BASED, reviewed="7070051190f64fca0a1f"),
    ("tapir", "GetGridElements"): CommandMetadata(SIZE_BASED, reviewed="a3c501fddeff57a599ae"),
    ("tapir", "GetGridSettings"): CommandMetadata(SIZE_BASED, reviewed="3b5284dec94ab832437a"),
    ("tapir", "GetGroupsOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "groupGuids", ("ErrorItem",)),
        count_field="groupGuids",
        reviewed="f7c93351a92c1fdb308f",
    ),
    ("tapir", "GetHierarchicalElementOwners"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "owners", ("ErrorItem",)),
        reviewed="8b2ad72aab3224147eaf",
    ),
    ("tapir", "GetHotlinkDesignOptionTableDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("hotlinkNodes", "hotlinkDesignOptionTables", ("ErrorItem",)),
        reviewed="5226baf2536ed7ca965d",
    ),
    ("tapir", "GetHotlinkDesignOptionTables"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("hotlinks", "hotlinkDesignOptionTables", ("ErrorItem",)),
        reviewed="089869e6ef275b19af55",
    ),
    ("tapir", "GetHotlinkOwnersOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "hotlinkOwners", ("ErrorItem",)),
        reviewed="be9dfc5a241e697ffc45",
    ),
    ("tapir", "GetHotlinkProxyElementTable"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("hotlinkInstances", "proxyElementTables", ("ErrorItem",)),
        reviewed="0cc14f8ecc0c17b108ad",
    ),
    ("tapir", "GetHotlinkSourceStatus"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("hotlinks", "hotlinkSourceStatuses", ("ErrorItem",)),
        reviewed="02a231a9a62dc88e9847",
    ),
    ("tapir", "GetHotlinks"): CommandMetadata(SIZE_BASED, reviewed="90bea1b6671d81fcc12b"),
    ("tapir", "GetHotspotsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "hotspotsOfElements", ("ErrorItem",)),
        reviewed="8d7a70ff1baeb2a525cc",
    ),
    ("tapir", "GetIFCAssignments"): CommandMetadata(SIZE_BASED, reviewed="4fdccb52a00357eda707"),
    ("tapir", "GetIFCAttributesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementIFCAttributes", ("ErrorItem",)),
        reviewed="49cd5584292b25d16dda",
    ),
    ("tapir", "GetIFCClassificationReferencesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementIFCClassificationReferences", ("ErrorItem",)),
        reviewed="413c89bf9c799f19f622",
    ),
    ("tapir", "GetIFCExportTranslators"): CommandMetadata(SIZE_BASED, reviewed="756fd3f76a2ec463a44a"),
    ("tapir", "GetIFCIdsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementIFCIds", ("ErrorItem",)),
        reviewed="4b3403c5d0a4e55fc5ec",
    ),
    ("tapir", "GetIFCPropertiesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementIFCProperties", ("ErrorItem",)),
        reviewed="f6db0c4cadb6bcd9f16d",
    ),
    ("tapir", "GetIFCSpatialStructure"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elements", ("ErrorItem",)),
        reviewed="98b27a621131d79c0f3e",
    ),
    ("tapir", "GetIFCTypeOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementIFCTypes", ("ErrorItem",)),
        reviewed="783f3195d49143d91b14",
    ),
    ("tapir", "GetIssues"): CommandMetadata(SIZE_BASED, reviewed="5ebe35957344bbc91300"),
    ("tapir", "GetKeynoteAutoTexts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("keynoteItems", "autoTexts", ("ErrorItem",)),
        reviewed="ea3f2998131d86ef39ce",
    ),
    ("tapir", "GetKeynoteTree"): CommandMetadata(SIZE_BASED, reviewed="bae048623730768ae542"),
    ("tapir", "GetLCSOfAnalyticalMembers"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("memberParts", "localCoordinateSystems", ("ErrorItem",)),
        reviewed="9cb20e9a544c6a0c216d",
    ),
    ("tapir", "GetLast3DDefaultLevels"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementTypes", "levels", ()),
        reviewed="fdc1994a6638c38fd088",
    ),
    ("tapir", "GetLastValidEmbeddedLibraryPartName"): CommandMetadata(SIZE_BASED, reviewed="d444e0d7b4f055af944e"),
    ("tapir", "GetLayerCombinations"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributes", "layerCombinations", ("ErrorItem",)),
        reviewed="d5792c096350af0e8081",
    ),
    ("tapir", "GetLayerOfElementDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementTypes", "layersOfElementDefaults", ("ErrorItem",)),
        reviewed="8d4f11cc731b92182260",
    ),
    ("tapir", "GetLayoutCustomScheme"): CommandMetadata(SIZE_BASED, reviewed="00880705fd9096d069ba"),
    ("tapir", "GetLayoutSettings"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("layoutDatabaseIds", "layoutSettings", ()),
        reviewed="d61093a047841c81b259",
    ),
    ("tapir", "GetLayoutSubsetSettings"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "subsetSettings", ("ErrorItem",)),
        reviewed="043b5e1528a35d6f04eb",
    ),
    ("tapir", "GetLibPartTransformations"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "transformations", ("ErrorItem",)),
        reviewed="f76a5af89fbbd5cc7df3",
    ),
    ("tapir", "GetLibraries"): CommandMetadata(SIZE_BASED, reviewed="a52aa2969a647ed8a3fe"),
    ("tapir", "GetLibrariesOfLibParts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraries", ("LibraryOfLibraryPart",)),
        reviewed="a187705328d2f666113e",
    ),
    ("tapir", "GetLibraryPart2DPrimitives"): CommandMetadata(SIZE_BASED, reviewed="41cae8ff1039881754a6"),
    ("tapir", "GetLibraryPartCustomSection"): CommandMetadata(SIZE_BASED, reviewed="d338899fb7b70f3ce8e1"),
    ("tapir", "GetLibraryPartDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts", ("ErrorItem",)),
        reviewed="998ccba9286484719c8e",
    ),
    ("tapir", "GetLibraryPartFileInfo"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("files", "files", ("ErrorItem",)),
        reviewed="f3c27a015fc2b25283fb",
    ),
    ("tapir", "GetLibraryPartIdentities"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "identities", ("ErrorItem",)),
        reviewed="bce12ac068f602cdb790",
    ),
    ("tapir", "GetLibraryPartMetadata"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts", ("ErrorItem",)),
        reviewed="02311138116adfc2644b",
    ),
    ("tapir", "GetLibraryPartOriginalLocations"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "locations", ("ErrorItem",)),
        reviewed="30d66ff4365c49141e31",
    ),
    ("tapir", "GetLibraryPartParameterValues"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts", ("ErrorItem",)),
        reviewed="7878f38a4dc932074db3",
    ),
    ("tapir", "GetLibraryPartPictures"): CommandMetadata(SIZE_BASED, reviewed="263d8ff9f7bdd352e54e"),
    ("tapir", "GetLibraryPartScripts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts", ("ErrorItem",)),
        reviewed="66a85bdfe142bbbdd73d",
    ),
    ("tapir", "GetLibraryPartSection"): CommandMetadata(SIZE_BASED, reviewed="2022e2915a808b791a40"),
    ("tapir", "GetLibraryPartSections"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts", ("ErrorItem",)),
        reviewed="1721e29c14bba8fe8905",
    ),
    ("tapir", "GetLibraryPartTypeDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts", ("ErrorItem",)),
        reviewed="2375b5049434a31cee97",
    ),
    ("tapir", "GetLineFromUser"): CommandMetadata(SIZE_BASED, reviewed="40d4f1f45b1f0edec8d3"),
    ("tapir", "GetLinkedPropertyObjectsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "linkedPropertyObjectsOfElements", ("ErrorItem",)),
        reviewed="77111c04b54e296f7bcf",
    ),
    ("tapir", "GetLinksOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "linksOfElements", ("ErrorItem",)),
        reviewed="8a94bfa2a04070e27c8d",
    ),
    ("tapir", "GetLockableObjectSetStatus"): CommandMetadata(SIZE_BASED, reviewed="b6fc64a17f4476ad57e1"),
    ("tapir", "GetMEPDistributionSystems"): CommandMetadata(SIZE_BASED, reviewed="a75adaa0fe0966d2165b"),
    ("tapir", "GetMEPElementDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementDetails", ("ErrorItem",)),
        reviewed="0dfbce4b06d7c4734669",
    ),
    ("tapir", "GetMEPElements"): CommandMetadata(
        SIZE_BASED,
        reason="The input lists filter the project's MEP elements.",
        reviewed="d175e417d41547a4159d",
    ),
    ("tapir", "GetMEPPhysicalSystemsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "physicalSystemsOfElements", ()),
        reviewed="129cde5faf829c71e649",
    ),
    ("tapir", "GetMEPPorts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementPorts", ("ErrorItem",)),
        reviewed="572f872b62e097692613",
    ),
    ("tapir", "GetMEPPreferenceTableContainers"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("domains", "containers", ("ErrorItem",)),
        reviewed="34124588d813eee5d5ff",
    ),
    ("tapir", "GetMEPPreferenceTableRows"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("keys", "rows", ("ErrorItem",)),
        reviewed="cec6872897339280359a",
    ),
    ("tapir", "GetMEPPreferenceTables"): CommandMetadata(SIZE_BASED, reviewed="e13720c7d37d54fed109"),
    ("tapir", "GetMEPRoutingElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "routingElements", ("ErrorItem",)),
        reviewed="ecd508aab6c1738951ca",
    ),
    ("tapir", "GetMEPRoutingParameters"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "routingParameters", ("ErrorItem",)),
        reviewed="b9ae4133a89320df9ef7",
    ),
    ("tapir", "GetMEPSystemGroups"): CommandMetadata(
        SIZE_BASED, outcome_lists=(OutcomeList("systemGroups", ("ErrorItem",)),), reviewed="a68ae221b9b9535564e1"
    ),
    ("tapir", "GetMEPSystems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "mepSystems", ("ErrorItem",)),
        reviewed="3574d08256e0f06495e7",
    ),
    ("tapir", "GetMEPToolDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("domains", "toolDefaults", ()),
        reviewed="0c8dc95c095b7edd59db",
    ),
    ("tapir", "GetMagicWandSettings"): CommandMetadata(SIZE_BASED, reviewed="f35540cfeacdd06b1bfa"),
    ("tapir", "GetMainGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("groups", "mainGroups", ("ErrorItem",)),
        count_field="mainGroups",
        reviewed="b3f96c796fb4c012f583",
    ),
    ("tapir", "GetMarkerParametersOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "markerParametersOfElements", ("ErrorItem",)),
        reviewed="71f1ab3122230933beab",
    ),
    ("tapir", "GetMarquee"): CommandMetadata(SIZE_BASED, reviewed="cfb9175ca4a0c9bd6577"),
    ("tapir", "GetMergedElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "elementMerges", ("ErrorItem",)),
        reviewed="186b9356e3f4bc9694cd",
    ),
    ("tapir", "GetMissingAttributes"): CommandMetadata(
        SIZE_BASED,
        summary_fields=("warnings",),
        reason="The input lists limit a search of the project.",
        reviewed="357f88413473d385e310",
    ),
    ("tapir", "GetMissingLibPartNames"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "libPartNames", ("ErrorItem",)),
        reviewed="dcd0b62dc932f3c9f47d",
    ),
    ("tapir", "GetModelExtent"): CommandMetadata(SIZE_BASED, reviewed="cfbe852072386d44c8f1"),
    ("tapir", "GetModelSummary"): CommandMetadata(
        SIZE_BASED,
        summary_fields=("elementCount",),
        outcome_lists=(
            OutcomeList("byProperty", ("ErrorItem",), unit="property"),
            OutcomeList("executionResultForDatabases", ("FailedExecutionResult",), unit="database"),
        ),
        reason="byProperty follows the optional groupByProperties, so it is an outcome list, not a positional one.",
        reviewed="434a5773f946715cc318",
    ),
    ("tapir", "GetModelViewOptionDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("modelViewOptions", "modelViewOptionDetails", ("ErrorItem",)),
        reviewed="c8ae6d954ffe9b8b6846",
    ),
    ("tapir", "GetModelViewOptions"): CommandMetadata(SIZE_BASED, reviewed="d4058dc752e400508b4b"),
    ("tapir", "GetModulData"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("names", "modulData", ("ErrorItem",)),
        reviewed="ecd544b1e07287f76981",
    ),
    ("tapir", "GetNavigatorItemTree"): CommandMetadata(SIZE_BASED, reviewed="640e7183a1fe36a92562"),
    ("tapir", "GetNavigatorParentItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "parentItems", ("ErrorItem",)),
        reviewed="a38b83f541a7535fe6dd",
    ),
    ("tapir", "GetNoteAutoTextKeywords"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("autoTextIds", "keywords", ("ErrorItem",)),
        reviewed="052bba9dc19ecc9911b2",
    ),
    ("tapir", "GetNoteAutotexts"): CommandMetadata(SIZE_BASED, reviewed="4a3264cada11fc6cd1ca"),
    ("tapir", "GetOpeningDefault"): CommandMetadata(SIZE_BASED, reviewed="6a586d3d703c8f0f68a8"),
    ("tapir", "GetOpeningDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "openings", ("ErrorItem",)),
        reviewed="3d61b610b4db4b49189f",
    ),
    ("tapir", "GetOpeningFloorPlanParameters"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "openings", ("ErrorItem",)),
        reviewed="64a164be2e705c67e0e2",
    ),
    ("tapir", "GetOpeningSymbolParameters"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "openings", ("ErrorItem",)),
        reviewed="345ddace903e43654715",
    ),
    ("tapir", "GetOpeningTransformations"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "openingTransformations", ("ErrorItem",)),
        reviewed="44902b7080fa48b28f48",
    ),
    ("tapir", "GetPens"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("indices", "pens", ("ErrorItem",)),
        reviewed="b4d23eaba6ab7014c860",
    ),
    ("tapir", "GetPointFromUser"): CommandMetadata(SIZE_BASED, reviewed="30b3945baa977841f018"),
    ("tapir", "GetPolygonFromUser"): CommandMetadata(SIZE_BASED, reviewed="117591a025cd5354026f"),
    ("tapir", "GetPolygonVertexIdsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "polygonVertexIdsOfElements", ("ErrorItem",)),
        reviewed="da7d6cafa5ec2ed46b24",
    ),
    ("tapir", "GetPrinterAndPlotterInfo"): CommandMetadata(SIZE_BASED, reviewed="b2bd83969357fce5dfa6"),
    ("tapir", "GetPrinterInfo"): CommandMetadata(SIZE_BASED, reviewed="2e720cc44e74c680e399"),
    ("tapir", "GetProductVersionInfo"): CommandMetadata(SIZE_BASED, reviewed="5f00c9841a2685f0100a"),
    ("tapir", "GetProfileValuesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "profileValuesOfElements", ("ErrorItem",)),
        reviewed="1cd7d37063d97cfa1280",
    ),
    ("tapir", "GetProfiles"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "profiles", ("ErrorItem",)),
        reviewed="5dddc0b00249f5401592",
    ),
    ("tapir", "GetProjectData"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("names", "values", ("ErrorItem",)),
        reviewed="24850143c1ea9a6c3d80",
    ),
    ("tapir", "GetProjectDataKeys"): CommandMetadata(SIZE_BASED, reviewed="0cfebc4207744e28d794"),
    ("tapir", "GetProjectInfo"): CommandMetadata(SIZE_BASED, reviewed="270ec68c46324cf021ec"),
    ("tapir", "GetProjectInfoFields"): CommandMetadata(SIZE_BASED, reviewed="32578f83b0dcab43da96"),
    ("tapir", "GetProjectInfoGroups"): CommandMetadata(SIZE_BASED, reviewed="418872c38df0c434ab52"),
    ("tapir", "GetProjectNotes"): CommandMetadata(SIZE_BASED, reviewed="b94e75f639b3f9626083"),
    ("tapir", "GetProjectPreferences"): CommandMetadata(SIZE_BASED, reviewed="beb00942748b25148230"),
    ("tapir", "GetPropertiesOfToolDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementTypes", "propertiesOfToolDefaults", ("ErrorItem",)),
        reviewed="60f894693b2473383ce4",
    ),
    ("tapir", "GetPropertyAvailabilityOfDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("properties", "propertyAvailabilities", ("ErrorItem",)),
        reviewed="e8e8f026cf1251d0b951",
    ),
    ("tapir", "GetPropertyDefinitionsOfAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "propertyDefinitionsOfAttributes", ("ErrorItem",)),
        reviewed="a55dd1b357977b67e091",
    ),
    ("tapir", "GetPropertyDefinitionsOfElementComponents"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elementComponents", "propertyDefinitionsOfElementComponents", ("ErrorItem",)),
        reviewed="bfd5954f1d28ffbadf0b",
    ),
    ("tapir", "GetPropertyEditability"): CommandMetadata(
        SIZE_BASED,
        outcome_lists=(
            OutcomeList("editabilityOfElements", ("ErrorItem",)),
            OutcomeList("editabilityOfElementTypeDefaults", ("ErrorItem",)),
            OutcomeList("editabilityOfPropertyDefinitionDefaults", ("ErrorItem",)),
        ),
        reason="Elements, element types and property defaults yield independent outcome lists.",
        reviewed="3e1a21408f32f636cb6a",
    ),
    ("tapir", "GetPropertyExpressionReferences"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("propertyIds", "references", ("ErrorItem",)),
        reviewed="8d3ca96f8771a7510e17",
    ),
    ("tapir", "GetPropertyObjectsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "propertyObjectsOfElements", ("ErrorItem",)),
        reviewed="76affe52708971e9a4d3",
    ),
    ("tapir", "GetPropertyValueSummary"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("properties", "propertyValueSummaries", ("ErrorItem",)),
        outcome_lists=(OutcomeList("executionResultForDatabases", ("FailedExecutionResult",), unit="database"),),
        reviewed="f13f984beece162403e6",
    ),
    ("tapir", "GetPropertyValuesOfAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "propertyValuesForAttributes", ("ErrorItem",), cells="propertyValues"),
        reviewed="64f1bec278b6d519a772",
    ),
    ("tapir", "GetPropertyValuesOfElementComponents"): CommandMetadata(
        SIZE_BASED,
        positional=Positional(
            "elementComponents", "propertyValuesForElementComponents", ("ErrorItem",), cells="propertyValues"
        ),
        reason="Components form the returned row axis. Properties form an independent column axis.",
        reviewed="b9fb642d246e3cbe48ad",
    ),
    ("tapir", "GetPropertyValuesOfElementDefaults"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("properties", "propertyValues", ("PropertyValueErrorItem",)),
        reviewed="6cdb7093e7fbf600cfb4",
    ),
    ("tapir", "GetPropertyValuesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "propertyValuesForElements", ("ErrorItem",), cells="propertyValues"),
        reason="Only the element rows align. Properties form an independent column axis.",
        reviewed="c23a2305a0ce7739a7fb",
    ),
    ("tapir", "GetPublisherSets"): CommandMetadata(SIZE_BASED, reviewed="0ab526852cb716740ae6"),
    ("tapir", "GetQuantitiesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "quantitiesOfElements", ("ErrorItem",)),
        reviewed="18e107760ddeb5144567",
    ),
    ("tapir", "GetRailingSegmentPatterns"): CommandMetadata(
        SIZE_BASED, positional=Positional("elements", "railings", ("ErrorItem",)), reviewed="be18ca232eb5913741d6"
    ),
    ("tapir", "GetRelationsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "relations", ("ErrorItem",)),
        reviewed="01dd6f7e4630351146e5",
    ),
    ("tapir", "GetRenderingScenes"): CommandMetadata(SIZE_BASED, reviewed="7cb7678e20b7b2b2010e"),
    ("tapir", "GetRenovationFilters"): CommandMetadata(SIZE_BASED, reviewed="d4c619717005e65f5950"),
    ("tapir", "GetRenovationStatusNames"): CommandMetadata(
        SIZE_BASED, outcome_lists=(OutcomeList("renovationStatuses", ("ErrorItem",)),), reviewed="930a80a3f2a47515f6fc"
    ),
    ("tapir", "GetRenovationStatusOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "renovationStatuses", ("ErrorItem",)),
        reviewed="4e12e169bfda5510ecf5",
    ),
    ("tapir", "GetReservationStatusOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "reservationStatuses", ("ErrorItem",)),
        reviewed="9e2dd359b28ffc285bbf",
    ),
    ("tapir", "GetRevisionChangeCustomScheme"): CommandMetadata(SIZE_BASED, reviewed="7a32ae8c21018100f04c"),
    ("tapir", "GetRevisionChanges"): CommandMetadata(SIZE_BASED, reviewed="301caaa9bab222b6ed49"),
    ("tapir", "GetRevisionChangesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "revisionChangesOfElements", ("ErrorItem",)),
        reviewed="f0121f10fea7d99b50eb",
    ),
    ("tapir", "GetRevisionIssues"): CommandMetadata(SIZE_BASED, reviewed="8dc02cd326a3c228da8e"),
    ("tapir", "GetRoofPlanes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "roofPlanesOfElements", ("ErrorItem",)),
        reviewed="d35354d4c1d94d5bdc86",
    ),
    ("tapir", "GetRoomImage"): CommandMetadata(SIZE_BASED, reviewed="133bb69eef6aae73fb92"),
    ("tapir", "GetSchedules"): CommandMetadata(SIZE_BASED, reviewed="d914dc1632f02c6c889f"),
    ("tapir", "GetSectionElements"): CommandMetadata(
        SIZE_BASED,
        outcome_lists=(OutcomeList("executionResultForDatabases", ("FailedExecutionResult",)),),
        reason="One entry per searched database; the elements in it are what the search found.",
        reviewed="e21eaadc2bb1bc4b488f",
    ),
    ("tapir", "GetSectionsAndElevationsDetails"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "detailsOfElements", ("ErrorItem",)),
        reviewed="dd2492bb675711950b66",
    ),
    ("tapir", "GetSelectedElements"): CommandMetadata(
        HANDLE_PREFERRED, count_field="elements", reviewed="095560c98683b1f26d0d"
    ),
    ("tapir", "GetShapePrimitivesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "shapePrimitivesOfElements", ("ErrorItem",)),
        reviewed="fccf9bfbae9649b45146",
    ),
    ("tapir", "GetSkylightHolePolygons"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "skylightHolePolygons", ("ErrorItem",)),
        reviewed="18022c5ee284b606a6fb",
    ),
    ("tapir", "GetSnapPointsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "snapPointsOfElements", ("ErrorItem",)),
        reviewed="4ce1c41c3e8f8e270432",
    ),
    ("tapir", "GetSolidElementLinks"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "solidLinks", ()),
        reviewed="a96757cf0c0cbb074faa",
    ),
    ("tapir", "GetSpecialFolders"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("folderTypes", "folderPaths", ("ErrorItem",)),
        reviewed="84840290f0da2416af0a",
    ),
    ("tapir", "GetSplineMaxDistances"): CommandMetadata(
        SIZE_BASED, positional=Positional("splines", "results", ("ErrorItem",)), reviewed="ab0d5ae3afee64c62bab"
    ),
    ("tapir", "GetStories"): CommandMetadata(SIZE_BASED, reviewed="6e24a4b6c271edea1d06"),
    ("tapir", "GetStoryControlPrimitives"): CommandMetadata(SIZE_BASED, reviewed="c67e10c0c294665d701c"),
    ("tapir", "GetStructureDisplay"): CommandMetadata(SIZE_BASED, reviewed="054ddff08650c3d48339"),
    ("tapir", "GetSubelementsOfHierarchicalElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "subelements", ()),
        reviewed="1802a9620bd34ecf0536",
    ),
    ("tapir", "GetSunSettings"): CommandMetadata(SIZE_BASED, reviewed="9fe8825aedcb5a3cf673"),
    ("tapir", "GetSurfaceQuantitiesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "surfaceQuantitiesOfElements", ("ErrorItem",)),
        reason="Covering elements are shared context, not a parallel input list.",
        reviewed="45365e89968a08a35ba8",
    ),
    ("tapir", "GetSurfaceTypesOfElements"): CommandMetadata(
        SIZE_BASED, positional=Positional("elements", "surfaceTypes", ("ErrorItem",)), reviewed="a90b3672f65c72601a22"
    ),
    ("tapir", "GetSurfaces"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "surfaces", ("ErrorItem",)),
        reviewed="f7462e99f3cd12702929",
    ),
    ("tapir", "GetSurveyPointTransformation"): CommandMetadata(SIZE_BASED, reviewed="ecc3d52e95ce8e4c4bd9"),
    ("tapir", "GetSuspendGroupsMode"): CommandMetadata(SIZE_BASED, reviewed="0a4c77f7095fc5ab1ed0"),
    ("tapir", "GetTeamworkAccessRights"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("accessRights", "accessRights", ()),
        reviewed="d89d319aaccd09191cff",
    ),
    ("tapir", "GetTeamworkOwnersOfDatabases"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("databases", "owners", ("ErrorItem",)),
        reviewed="03f3f5c190a26e0002d3",
    ),
    ("tapir", "GetTeamworkProjectInfo"): CommandMetadata(SIZE_BASED, reviewed="04fdcc7ad170661aa670"),
    ("tapir", "GetTeamworkRightsOfObjects"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("objectIds", "rights", ("ErrorItem",)),
        reviewed="362e77409f5e097cf152",
    ),
    ("tapir", "GetTeamworkStatus"): CommandMetadata(SIZE_BASED, reviewed="2d7c33551581dc5628d3"),
    ("tapir", "GetTextureCoordinates"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "textureCoordinates", ("ErrorItem",)),
        reviewed="b4fffa35eb02c5c7c850",
    ),
    ("tapir", "GetToolboxItems"): CommandMetadata(SIZE_BASED, reviewed="dc2f9e166e9e35689e84"),
    ("tapir", "GetTypedPropertyValuesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "propertyValuesForElements", ("ErrorItem",)),
        reason="Only the element rows align. Properties form an independent column axis.",
        reviewed="b61ea64340c82380d0d7",
    ),
    ("tapir", "GetURLReferencesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "urlReferences", ("ErrorItem",)),
        reviewed="d52a25cc2c56388ad7b4",
    ),
    ("tapir", "GetUnusedAttributes"): CommandMetadata(
        SIZE_BASED,
        summary_fields=("warnings",),
        reason="types limits a search; the types come back in a fixed order.",
        reviewed="15ab2eeb4750dc5f2357",
    ),
    ("tapir", "GetUnusedLibraryParts"): CommandMetadata(
        SIZE_BASED, summary_fields=("warnings",), reviewed="8910cd08f075edc6808d"
    ),
    ("tapir", "GetUsedAttributes"): CommandMetadata(SIZE_BASED, reviewed="f2b9c981370d140edfe9"),
    ("tapir", "GetUserDataOfAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "userDataOfAttributes", ("ErrorItem",)),
        reviewed="dad0c2549849141b2825",
    ),
    ("tapir", "GetUserDataOfGroups"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("groups", "userDataOfGroups", ("ErrorItem",)),
        reviewed="7d2e97f2355d7f48dde6",
    ),
    ("tapir", "GetUserGSID"): CommandMetadata(SIZE_BASED, reviewed="0e4be42e18acbe0c2027"),
    ("tapir", "GetView2DTransformations"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "transformations", ("ErrorItem",)),
        reason="With databases instead of navigatorItemIds, the results follow the databases.",
        reviewed="46c5f98b6dca60e50abb",
    ),
    ("tapir", "GetViewOptions"): CommandMetadata(SIZE_BASED, reviewed="0bf0036350f07559886c"),
    ("tapir", "GetViewSettings"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "viewSettings", ("ErrorItem",)),
        reviewed="123d7c1f9e8107b936bd",
    ),
    ("tapir", "GetVisibleSkinStatus"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "visibleSkinStatuses", ("ErrorItem",)),
        reviewed="87c75ced88dfa4787e44",
    ),
    ("tapir", "GetZoneBoundaries"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("zones", "zoneBoundariesOfZones", ("ErrorItem",)),
        reviewed="0b1f5eb44518b9d11965",
    ),
    ("tapir", "GetZoneLabelingSettings"): CommandMetadata(SIZE_BASED, reviewed="379a93c75ff73fe4bf78"),
    ("tapir", "GetZoneReductions"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "reductionsOfZones", ("ErrorItem",)),
        reviewed="4aef7a94b3a51e93b13b",
    ),
    ("tapir", "GetZoneStampOfDefaults"): CommandMetadata(SIZE_BASED, reviewed="963f94ff3a3c624cbb84"),
    ("tapir", "GrantElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="af173a17824a8ecef41b"
    ),
    ("tapir", "GrantProjectData"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="1b8c536fd7385b4c6ad6"
    ),
    ("tapir", "HighlightElements"): CommandMetadata(
        SIZE_BASED,
        summary_fields=("success", "error"),
        reason="highlightedColors pairs with elements by index, but nothing aligns them when elements is filtered.",
        reviewed="a0b0d4895da88775b7d3",
    ),
    ("tapir", "IFCFileOperation"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="0ccfee84535763a2acea"
    ),
    ("tapir", "ImportAttributesFromProject"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeTypes", "attributesByType", ("ErrorItem",)),
        reviewed="15ce63c60a47043f7dc6",
    ),
    ("tapir", "ImportClassificationsXml"): CommandMetadata(SIZE_BASED, reviewed="be4a26be51d516413df9"),
    ("tapir", "ImportFavorites"): CommandMetadata(
        SIZE_BASED,
        summary_fields=("success",),
        reason="Returns the names that are new in the project, sorted.",
        reviewed="f84845bc9c0f827de932",
    ),
    ("tapir", "ImportIssuesFromBCF"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="223970844c682f01fac5"
    ),
    ("tapir", "ImportMarkupsFromPDF"): CommandMetadata(
        HANDLE_PREFERRED, count_field="issues", summary_fields=("executionResult",), reviewed="7f9239423acbc71254eb"
    ),
    ("tapir", "ImportPropertiesXml"): CommandMetadata(SIZE_BASED, reviewed="c3de065be236d1821f13"),
    ("tapir", "InsertStory"): CommandMetadata(SIZE_BASED, reviewed="c3f5a424f02966c5cd04"),
    ("tapir", "InterpretAutoTexts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("autoTexts", "values", ("ErrorItem",)),
        reviewed="c8dedfd3cd4786dc9382",
    ),
    ("tapir", "InterpretGDLScript3D"): CommandMetadata(SIZE_BASED, reviewed="598167f99c8452b35533"),
    ("tapir", "IsLibraryPartSubtypeOf"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "results", ("ErrorItem",)),
        reviewed="7d3dd6eb0a7b630d7959",
    ),
    ("tapir", "IsUsableGDLString"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("strings", "results", ()),
        reviewed="24142b07d4c1e03ad359",
    ),
    ("tapir", "LinkElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("links", "executionResults", ("FailedExecutionResult",)),
        reviewed="f9e13aed002c2989155d",
    ),
    ("tapir", "LockElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="a2b527fd6e00978a9765"
    ),
    ("tapir", "MakePropertyAvailableForElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="48f253728cd97d27d6ef"
    ),
    ("tapir", "MakePropertyUnavailableForElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="2df2e95facab5eb9d05d"
    ),
    ("tapir", "MeasureTexts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("texts", "measurements", ("ErrorItem",)),
        reviewed="b0bf0939448118c5694b",
    ),
    ("tapir", "MergeElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="3ade61442e1886792876"
    ),
    ("tapir", "MergeFile"): CommandMetadata(
        HANDLE_PREFERRED,
        count_field="elements",
        reason="Returns the IDs of every merged element.",
        reviewed="8848a1d396e59f417ca7",
    ),
    ("tapir", "MirrorElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithMirrorAxes", "executionResults", ("FailedExecutionResult",)),
        reviewed="75dee39f95eb06453684",
    ),
    ("tapir", "ModelToScreen"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("coordinates", "screenPoints", ("ErrorItem",)),
        reviewed="7a118774905c6ac89cf6",
    ),
    ("tapir", "ModifyAngleDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("angleDimensionsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="a5a04e88b4fa16ad4924",
    ),
    ("tapir", "ModifyAssociativeDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("dimensionsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="6bc89981072de79e4eb0",
    ),
    ("tapir", "ModifyBeams"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("beamsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="e0761b3cf5df303b148d",
    ),
    ("tapir", "ModifyCameraSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("cameraSets", "executionResults", ("FailedExecutionResult",)),
        reviewed="49cec322391a7436c598",
    ),
    ("tapir", "ModifyCameras"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("cameras", "executionResults", ("FailedExecutionResult",)),
        reviewed="436c118311e98b362c4d",
    ),
    ("tapir", "ModifyChangeMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("changeMarkersWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="83fa6517256c94eed56d",
    ),
    ("tapir", "ModifyColumns"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("columnsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="fd3ba87d95c03b1a6f86",
    ),
    ("tapir", "ModifyCurtainWallClasses"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("curtainWallsWithClasses", "executionResults", ("FailedExecutionResult",)),
        reviewed="19dad81ff613ae566b9f",
    ),
    ("tapir", "ModifyCurtainWallFrames"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("framesWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="9df69b517f89e99e8351",
    ),
    ("tapir", "ModifyCurtainWallPanels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("panelsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="71c81b7eea83433f983b",
    ),
    ("tapir", "ModifyCurtainWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("curtainWallsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="3ced1834b099d808a9fd",
    ),
    ("tapir", "ModifyDetailMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("detailMarkersWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="00ae2b983949fe3dfb01",
    ),
    ("tapir", "ModifyDoors"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("doorsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="c06bb8f3b5d5cd7997ce",
    ),
    ("tapir", "ModifyElectricalCircuits"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalCircuitsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="eb1015a3f4fa42f74247",
    ),
    ("tapir", "ModifyElectricalDevices"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalDevicesData", "executionResults", ("FailedExecutionResult",)),
        reviewed="775878b4d9e7390b71e7",
    ),
    ("tapir", "ModifyElectricalPanels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalPanelsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="7c09ebbe52753c988764",
    ),
    ("tapir", "ModifyElectricalProjectSettings"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="aec925b282b78a36752e"
    ),
    ("tapir", "ModifyGraphicOverrideCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideCombinations", "executionResults", ("FailedExecutionResult",)),
        reviewed="3b66fd4994c37d307bde",
    ),
    ("tapir", "ModifyGraphicOverrideRules"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRules", "executionResults", ("FailedExecutionResult",)),
        reviewed="adea2124eb40d7a20968",
    ),
    ("tapir", "ModifyHatches"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hatchesWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="144c60d598bc997ae34c",
    ),
    ("tapir", "ModifyKeynoteFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("foldersData", "executionResults", ("FailedExecutionResult",)),
        reviewed="a707b4680a1d5e1f9294",
    ),
    ("tapir", "ModifyKeynoteItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("itemsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="f60a3f1376cf5d0e9e4d",
    ),
    ("tapir", "ModifyLabels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("labelsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="d223eeb3f131ba9af444",
    ),
    ("tapir", "ModifyLamps"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("lampsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="ca3b7fd1b9797212e293",
    ),
    ("tapir", "ModifyLayers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layers", "executionResults", ("FailedExecutionResult",)),
        reviewed="e0e5f777478e6c8bf0c6",
    ),
    ("tapir", "ModifyLevelDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("levelDimensionsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="3e6b46390f724836b861",
    ),
    ("tapir", "ModifyLibraryList"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(
            OutcomeList("addResults", ("FailedExecutionResult",)),
            OutcomeList("removeResults", ("FailedExecutionResult",)),
        ),
        reason="Separate additions and removals yield independent outcome lists.",
        reviewed="d4eebe58cc790a33daa4",
    ),
    ("tapir", "ModifyMEPElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="18d187c1b05b0815de80",
    ),
    ("tapir", "ModifyMEPPhysicalSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("physicalSystemsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="c9af5eefef4380b4e786",
    ),
    ("tapir", "ModifyMEPPorts"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("portsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="97d357a2122192e1d6c7",
    ),
    ("tapir", "ModifyMEPPreferenceTables"): CommandMetadata(
        SIZE_BASED,
        outcome_lists=(
            OutcomeList("addedTables", ("FailedExecutionResult",)),
            OutcomeList("tables", ("FailedExecutionResult",)),
            OutcomeList("deletedTables", ("FailedExecutionResult",)),
        ),
        reason="Added, modified and deleted tables yield independent outcome lists.",
        reviewed="c191bd09b50c70fc9a96",
    ),
    ("tapir", "ModifyMEPRoutingElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("routingElementsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="e76d69d6a39652f1f680",
    ),
    ("tapir", "ModifyMEPSystemGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("systemGroupsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="9b0a55f83bff483d6acd",
    ),
    ("tapir", "ModifyMeshes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("meshesData", "executionResults", ("FailedExecutionResult",)),
        reviewed="f0e0d6365896c6b7adaa",
    ),
    ("tapir", "ModifyMorphs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("morphsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="950e59c9b307dd5bc4a1",
    ),
    ("tapir", "ModifyObjects"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("objectsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="50e501b0dc0d45cfd4c7",
    ),
    ("tapir", "ModifyOpenings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="9cde9f9f699f9f9ca645",
    ),
    ("tapir", "ModifyPens"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("pens", "executionResults", ("FailedExecutionResult",)),
        reviewed="3b868542c90c4eeebcaf",
    ),
    ("tapir", "ModifyPictures"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("picturesWithDetails", "elements", ("ErrorItem",)),
        reason="A changed picture is replaced: elements holds the new IDs.",
        reviewed="f40b456cd043d051c0f9",
    ),
    ("tapir", "ModifyPolylines"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("polylinesWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="a75d4704147f9b0c43da",
    ),
    ("tapir", "ModifyPropertyValueOfElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="0bbbcb8c4cf6328495a2"
    ),
    ("tapir", "ModifyRadialDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("radialDimensionsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="44b9ba522a1189497a56",
    ),
    ("tapir", "ModifyRailings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("railingsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="e2e63c950abd7aa634f4",
    ),
    ("tapir", "ModifyRevisionIssues"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("revisionIssues", "executionResults", ("FailedExecutionResult",)),
        reviewed="cddb2b4ee31494f58baa",
    ),
    ("tapir", "ModifyRoofs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("roofsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="a84ad07e9347956cd295",
    ),
    ("tapir", "ModifySections"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("sectionsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="53f0a9c1102b185d0c61",
    ),
    ("tapir", "ModifyShells"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("shellsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="cdf1d91e152c18e82105",
    ),
    ("tapir", "ModifySkylights"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("skylightsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="a6e42eb6a2e633690973",
    ),
    ("tapir", "ModifySlabs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("slabsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="a16af2a3e3243ca17021",
    ),
    ("tapir", "ModifyStairs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("stairsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="7ec34282f6d88f4e992a",
    ),
    ("tapir", "ModifyStory"): CommandMetadata(SIZE_BASED, reviewed="12f76933e81f6f6a37be"),
    ("tapir", "ModifyTexts"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("textsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="af2481a47d15f5cbd6f2",
    ),
    ("tapir", "ModifyWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("wallsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="3776e399d41cb40e49fb",
    ),
    ("tapir", "ModifyWindows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("windowsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="88baad893ab672446ebb",
    ),
    ("tapir", "ModifyZones"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("zonesWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="72e4987471f7ab1ad840",
    ),
    ("tapir", "MoveAttributesAndFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(
            OutcomeList("attributeExecutionResults", ("FailedExecutionResult",)),
            OutcomeList("folderExecutionResults", ("FailedExecutionResult",)),
        ),
        reason="Independent attribute and folder outcome lists; there is no shared controlling axis.",
        reviewed="bc110be4eac3e8cc80ca",
    ),
    ("tapir", "MoveDesignOptionsToAnotherSet"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionAndSetPairs", "executionResults", ("FailedExecutionResult",)),
        reviewed="0feeea453a30502ac92b",
    ),
    ("tapir", "MoveElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithMoveVectors", "executionResults", ("FailedExecutionResult",)),
        reviewed="53b69191d1bcc001cb0c",
    ),
    ("tapir", "MoveElementsToDesignOptions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementDesignOptionPairs", "executionResults", ("FailedExecutionResult",)),
        reviewed="3f074763d7a3ab6824d1",
    ),
    ("tapir", "MoveFavoriteFolder"): CommandMetadata(
        SIZE_BASED,
        reason="folder is one path, not a list of items.",
        reviewed="4f10b7046fd09290314c",
    ),
    ("tapir", "MoveFavorites"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favorites", "executionResults", ("FailedExecutionResult",)),
        reason="targetPath is one hierarchical path shared by all favorites.",
        reviewed="1b4c8c61d3c62ae439aa",
    ),
    ("tapir", "MoveGraphicOverrideRules"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRules", "executionResults", ("FailedExecutionResult",)),
        reviewed="640b9206c29cd9b83f32",
    ),
    ("tapir", "MoveProjectInfoFields"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoFields", "executionResults", ("FailedExecutionResult",)),
        reviewed="1e5536c6b17d26b9b485",
    ),
    ("tapir", "MoveProjectInfoGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoGroups", "executionResults", ("FailedExecutionResult",)),
        reviewed="1b115f7f3f15e22f491c",
    ),
    ("tapir", "OpenLibraryPartInEditor"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="a22201e58facaca55260"
    ),
    ("tapir", "OpenProject"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="fd956abef8aea5d2161d"
    ),
    ("tapir", "PhotoRender"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="96ba11e745c53ce7c76e"
    ),
    ("tapir", "PlaceOpenings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsData", "elements", ("ErrorItem",)),
        count_field="elements",
        reviewed="cfdead7794cf8c2248d2",
    ),
    ("tapir", "PrintView"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="5897f104080c6dc74b59"
    ),
    ("tapir", "PublishPublisherSet"): CommandMetadata(
        SIZE_BASED,
        reason="Returns the files written, not one result per navigator item.",
        reviewed="c94ae072e34561fb652b",
    ),
    ("tapir", "ReadFavoritesFile"): CommandMetadata(SIZE_BASED, reviewed="8b597a6f90afc89a8593"),
    ("tapir", "RebuildCurrentDatabase"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="3df119b1adbee7a4a74e"
    ),
    ("tapir", "RebuildMEPRoutingElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("routingElements", "elements", ("ErrorItem",)),
        reviewed="65d3264f7d0bfefac043",
    ),
    ("tapir", "RebuildView"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="79cc4f436d88244d7270"
    ),
    ("tapir", "RecreateAngleDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("angleDimensions", "results", ("ErrorItem",)),
        count_field="results",
        reviewed="cc8487feccb3b6dde5c2",
    ),
    ("tapir", "RecreateCurtainWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("curtainWalls", "results", ("ErrorItem",)),
        count_field="results",
        reviewed="d541ba49dc64a793bd36",
    ),
    ("tapir", "RecreateDoors"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("doors", "results", ("ErrorItem",)),
        count_field="results",
        reviewed="7deca44fde14dae6c7e9",
    ),
    ("tapir", "RecreateRailings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("railings", "results", ("ErrorItem",)),
        count_field="results",
        reviewed="ea822854a87db8a55496",
    ),
    ("tapir", "RecreateSkylights"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("skylights", "results", ("ErrorItem",)),
        count_field="results",
        reviewed="beea916c4e73cd79a404",
    ),
    ("tapir", "RecreateStairs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("stairs", "results", ("ErrorItem",)),
        count_field="results",
        reviewed="599ccdaa1b86c309e31d",
    ),
    ("tapir", "RecreateWindows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("windows", "results", ("ErrorItem",)),
        count_field="results",
        reviewed="bc2bdc77c1f743c696db",
    ),
    ("tapir", "RecreateZones"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("zones", "results", ("ErrorItem",)),
        count_field="results",
        reviewed="137541cc33bbd6e88d75",
    ),
    ("tapir", "RedrawCurrentDatabase"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="1becb8e512fd14e7b224"
    ),
    ("tapir", "RefreshElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="33798aeb525002f2bab4",
    ),
    ("tapir", "RegularizePolygons"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("polygons", "results", ("ErrorItem",)),
        reviewed="845da6ce7c7f0afbe5c2",
    ),
    ("tapir", "RegularizePolylines"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("polylines", "results", ("ErrorItem",)),
        reviewed="6e36e2c6f36b18c0bad5",
    ),
    ("tapir", "ReindexAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributes", "attributes", ("ErrorItem",)),
        reviewed="5605bfe7cb79770a6718",
    ),
    ("tapir", "ReindexLayers"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("layers", "layers", ("ErrorItem",)),
        reviewed="1340d3172fe045b892ae",
    ),
    ("tapir", "ReleaseElementState"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="c47c82828b9d451d89e2"
    ),
    ("tapir", "ReleaseElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="fd9d9b99e93b7bafe2db"
    ),
    ("tapir", "ReleaseHotlinkCacheManagement"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="f62ef4af0ca8946aac54"
    ),
    ("tapir", "ReleaseLockableObjectSet"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="eae84795dacb2ee866f2"
    ),
    ("tapir", "ReleaseProjectData"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="bae1347e60ac1657fc48"
    ),
    ("tapir", "ReloadLibraries"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="91104ccee2af67172e3a"
    ),
    ("tapir", "RemoveElementNotificationClient"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="5790dad4fea7ecbead04"
    ),
    ("tapir", "RemoveElementTrimDirection"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementPairs", "executionResults", ("FailedExecutionResult",)),
        reviewed="24461c7ff65bc75b676a",
    ),
    ("tapir", "RemoveElementTrims"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementPairs", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="e06cde2b6600c4c77f72",
    ),
    ("tapir", "RemoveIFCClassificationReferencesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCClassificationReferences", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="b73716cfd3dc8c7c896e",
    ),
    ("tapir", "RemoveIFCPropertiesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCProperties", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="9191b3689d7d357a07c4",
    ),
    ("tapir", "RemovePropertyFromAttributes"): CommandMetadata(
        SIZE_BASED, summary_fields=("dryRun",), reviewed="7d6dbecf74ea60453054"
    ),
    ("tapir", "RemoveSolidElementLinks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("solidLinks", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="6f190b43b9913fa14b6e",
    ),
    ("tapir", "RenameAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributes", "executionResults", ("FailedExecutionResult",)),
        reviewed="8367bf2514d0442d1cb7",
    ),
    ("tapir", "RenameDesignOptionCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionCombinations", "executionResults", ("FailedExecutionResult",)),
        reviewed="cecfa7fcef6d8ade82a9",
    ),
    ("tapir", "RenameDesignOptionSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionSets", "executionResults", ("FailedExecutionResult",)),
        reviewed="b3e11f2f5a616acf0bc7",
    ),
    ("tapir", "RenameDesignOptions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptions", "executionResults", ("FailedExecutionResult",)),
        reviewed="3e9d1a9225ce4eef52a8",
    ),
    ("tapir", "RenameFavoriteFolder"): CommandMetadata(SIZE_BASED, reviewed="8c71258e97659070fc12"),
    ("tapir", "RenameFavorites"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("renames", "executionResults", ("FailedExecutionResult",)),
        reviewed="3a7f9151429decb071bc",
    ),
    ("tapir", "RenameGraphicOverrideRuleGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("ruleGroups", "executionResults", ("FailedExecutionResult",)),
        reviewed="d67ecffb5aff8bf0c75b",
    ),
    ("tapir", "RenameNavigatorItem"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="a245818de86ca2a2bdd0"
    ),
    ("tapir", "RenameProjectInfoFields"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoFields", "executionResults", ("FailedExecutionResult",)),
        reviewed="2aefa614c7d35c8fb9e1",
    ),
    ("tapir", "RenameProjectInfoGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoGroups", "executionResults", ("FailedExecutionResult",)),
        reviewed="3f84330ba23b8a8da0d6",
    ),
    ("tapir", "ReorderDesignOptionSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionSets", "executionResults", ("FailedExecutionResult",)),
        reviewed="3dad58b27bc922cb64c9",
    ),
    ("tapir", "ReorderDesignOptionsInSet"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptions", "executionResults", ("FailedExecutionResult",)),
        reviewed="bf95d6d0dcbeb4a4a76e",
    ),
    ("tapir", "ReorderNavigatorItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("orderedNavigatorItemIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="d82dfd6eb7dea06a48b1",
    ),
    ("tapir", "RequestProjectData"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="857cbdbe908d94626f98"
    ),
    ("tapir", "ReserveElements"): CommandMetadata(
        SIZE_BASED,
        reason="Returns only the conflicts and the items that are not elements.",
        reviewed="a50ef6a7504a3c8e77fb",
    ),
    ("tapir", "ReserveHotlinkCacheManagement"): CommandMetadata(SIZE_BASED, reviewed="8df03452f843623f1e6e"),
    ("tapir", "ReserveLockableObjectSet"): CommandMetadata(SIZE_BASED, reviewed="000e319e5805eeae747f"),
    ("tapir", "ReserveProjectData"): CommandMetadata(
        SIZE_BASED,
        reason="Returns only the conflicts.",
        reviewed="438f646741833d2e3c36",
    ),
    ("tapir", "ResetLibraries"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="b27117c73ece7fa53d6c"
    ),
    ("tapir", "ResetZoom"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="1da08222e87469e0c962"
    ),
    ("tapir", "ResolveNames"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("names", "results", ()),
        reviewed="2e7976675715cbe15679",
    ),
    ("tapir", "RotateCopyElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "copies", ()),
        reviewed="67522aadf8178a2fe918",
    ),
    ("tapir", "RotateElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithRotations", "executionResults", ("FailedExecutionResult",)),
        reviewed="b46c2eb1d1480898bf62",
    ),
    ("tapir", "RunActionCenterChecks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("checks", "executionResults", ("FailedExecutionResult",)),
        reviewed="824665934c7fc4891bc3",
    ),
    ("tapir", "RunParameterScriptOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="596893784edc1e3070d0",
    ),
    ("tapir", "SaveAsModuleFile"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="4861e4df57e68d32b194"
    ),
    ("tapir", "SaveCurrentWindowAsImage"): CommandMetadata(SIZE_BASED, reviewed="8bdbf639679ff1b71fb9"),
    ("tapir", "SaveProject"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="b3b9a5d144e74e8bee2a"
    ),
    ("tapir", "SaveProjectAsArchive"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="2a5a770f9e0bb4ac5f6f"
    ),
    ("tapir", "ScaleElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="24c23609243feb0f9c06",
    ),
    ("tapir", "ScreenToModel"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("screenPoints", "coordinates", ("ErrorItem",)),
        reviewed="a74e8293ac034fbfb711",
    ),
    ("tapir", "SearchFavorites"): CommandMetadata(SIZE_BASED, reviewed="1468291714b495187640"),
    ("tapir", "SearchLibraryParts"): CommandMetadata(SIZE_BASED, reviewed="375e3051aa2a597601f3"),
    ("tapir", "SearchProperties"): CommandMetadata(SIZE_BASED, reviewed="ff6921c3747d2f97bdd8"),
    ("tapir", "Set3DCutPlanes"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="71843e110fd24d0af0e6"
    ),
    ("tapir", "Set3DCutawayStatus"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="1fa7c5f36d59dfbe6675"
    ),
    ("tapir", "Set3DDocumentSettings"): CommandMetadata(SIZE_BASED, reviewed="8d2be2928d038ce136f3"),
    ("tapir", "Set3DFilterAndCutSettings"): CommandMetadata(SIZE_BASED, reviewed="b7012ac5471b66b4a02a"),
    ("tapir", "Set3DProjectionSettings"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="b33efb781d332975766f"
    ),
    ("tapir", "Set3DWindowSettings"): CommandMetadata(SIZE_BASED, reviewed="9095b0d673a863bd71ce"),
    ("tapir", "SetActiveDesignOptionsInCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("activeDesignOptionsInCombinations", "executionResults", ("FailedExecutionResult",)),
        reviewed="da055b1a72d74b3691b5",
    ),
    ("tapir", "SetActiveGraphicalOverrideCombination"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="2e8815d995854baa3d54"
    ),
    ("tapir", "SetActiveRenovationFilter"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="9f9a0658587aa880d27f"
    ),
    ("tapir", "SetAnalyticalGenerationSettingsToNoRule"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="ae9cd55296e091d2ca93"
    ),
    ("tapir", "SetAnalyticalReleases"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("releases", "executionResults", ("FailedExecutionResult",)),
        reviewed="78d56f7211133714e031",
    ),
    ("tapir", "SetAnalyticalVisibilitySettings"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="d406779f130671165254"
    ),
    ("tapir", "SetArchicadVisibility"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="5e239129888e4d17f702"
    ),
    ("tapir", "SetAutoIntersect"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="cea3c139a89d9e1e1d43"
    ),
    ("tapir", "SetBuiltInPropertyValuesOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributes", "executionResults", ("FailedExecutionResult",)),
        reviewed="f2f3c0440c23a3b8c503",
    ),
    ("tapir", "SetCategoryValuesOfDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults", ("FailedExecutionResult",)),),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reason="One result per element type and category value; neither input list aligns alone.",
        reviewed="9dd46d5366e702dbdb64",
    ),
    ("tapir", "SetCategoryValuesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional(
            "elementCategoryValues",
            "executionResults",
            ("FailedExecutionResult",),
        ),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="7f55c65f9a8f601e02d6",
    ),
    ("tapir", "SetClassificationsOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeClassifications", "executionResults", ("FailedExecutionResult",)),
        reviewed="69b997015bd158e478cb",
    ),
    ("tapir", "SetClassificationsOfElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementDefaultClassifications", "executionResults", ("FailedExecutionResult",)),
        reviewed="0358b0bb0764ddbd7248",
    ),
    ("tapir", "SetClassificationsOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional(
            "elementClassifications",
            "executionResults",
            ("FailedExecutionResult",),
        ),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="2487047de11069ffc8ed",
    ),
    ("tapir", "SetCurrentRenderingScene"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="becdc3f00db1dad987e7"
    ),
    ("tapir", "SetCurrentTool"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="afdcc381350f3aab49a1"
    ),
    ("tapir", "SetCurrentWindowDrawingScale"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="495199b1316ccb863408"
    ),
    ("tapir", "SetCustomCurveMemberStretch"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("stretches", "executionResults", ("FailedExecutionResult",)),
        reviewed="2964c226b8a58272e4e2",
    ),
    ("tapir", "SetDefaultDesignOption"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="db6781da5be3d27e15f0"
    ),
    ("tapir", "SetDesignOptionCombinationOfViews"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIdsWithCombination", "executionResults", ("FailedExecutionResult",)),
        reviewed="e3f04104dee6476135bf",
    ),
    ("tapir", "SetDetailsOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults", ("FailedExecutionResult",)),),
        reason="Openings whose drawIndex needs their host moved are handled first, and the results follow that order.",
        reviewed="598c24cb0dccae3bf51e",
    ),
    ("tapir", "SetDialogAutoClose"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="61ab25b0029c20861a16"
    ),
    ("tapir", "SetDocumentFrom3DDefaults"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="acae8940f2ced91a45e7"
    ),
    ("tapir", "SetElementFields"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithFields", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="de87fbd6809d25345e89",
    ),
    ("tapir", "SetElementInfoStrings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="6b27436007f61c88921c",
    ),
    ("tapir", "SetElementNotificationClient"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="698bab98f8d012c48569"
    ),
    ("tapir", "SetElementUserData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementUserData", "executionResults", ("FailedExecutionResult",)),
        reviewed="263e065d77dac21829e1",
    ),
    ("tapir", "SetFieldsOfElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("fieldsOfElementDefaults", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="cdd70a5b467beb1c434c",
    ),
    ("tapir", "SetGDLDate"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="1c09f57ca5380c137402"
    ),
    ("tapir", "SetGDLParametersOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithGDLParameters", "executionResults", ("FailedExecutionResult",)),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="f049221d1d7375ddfb6d",
    ),
    ("tapir", "SetGeoLocation"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="7f268b5020a44112ed7f"
    ),
    ("tapir", "SetGhostStorySettings"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="efbfdbca2459e45b11b8"
    ),
    ("tapir", "SetGraphicOverrideRuleGroupOrder"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="c670677c5d3271ecf410"
    ),
    ("tapir", "SetGraphicOverrideRuleOrder"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRuleGroups", "executionResults", ("FailedExecutionResult",)),
        reviewed="f74c8a7bfc4b8d409952",
    ),
    ("tapir", "SetGridSettings"): CommandMetadata(SIZE_BASED, reviewed="3509b668e50c3dfc2c3c"),
    ("tapir", "SetHotlinkDesignOptionTables"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkInstances", "executionResults", ("FailedExecutionResult",)),
        reviewed="6265f319c000255002d1",
    ),
    ("tapir", "SetIFCAttributesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCAttributeValues", "executionResults", ("FailedExecutionResult",)),
        reviewed="d4162d0e04316822f5e8",
    ),
    ("tapir", "SetIFCClassificationReferencesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCClassificationReferences", "executionResults", ("FailedExecutionResult",)),
        reviewed="a6988dd3f756466e4270",
    ),
    ("tapir", "SetIFCPropertiesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCPropertyValues", "executionResults", ("FailedExecutionResult",)),
        reviewed="e8752ed9cf5cf7c59822",
    ),
    ("tapir", "SetInteriorElevationsDetails"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("interiorElevationsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="92c4150b24ab517f10e8",
    ),
    ("tapir", "SetLast3DDefaultLevels"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="d58b7dfac94210034230"
    ),
    ("tapir", "SetLayerOfElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layersOfElementDefaults", "executionResults", ("FailedExecutionResult",)),
        reviewed="71759e105c204d09d41e",
    ),
    ("tapir", "SetLayoutSettings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layoutsData", "executionResults", ("FailedExecutionResult",)),
        reviewed="55ee871b08ea7c1b5f90",
    ),
    ("tapir", "SetLibraries"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="b3e4e03b0c5edb4930a5"
    ),
    ("tapir", "SetLibraryPartCustomSection"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="1b02c826094185031fd8"
    ),
    ("tapir", "SetLibraryPartMetadata"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("libraryParts", "executionResults", ("FailedExecutionResult",)),
        reviewed="b4da53ddf0b070fdad89",
    ),
    ("tapir", "SetLibraryPartParameters"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("libraryParts", "executionResults", ("FailedExecutionResult",)),
        reviewed="ed3b465511f354911bbb",
    ),
    ("tapir", "SetLibraryPartPictureImages"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="14a9549e2d8ed3246c46"
    ),
    ("tapir", "SetLibraryPartPictures"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="2e9f45ee6b67d069c48d"
    ),
    ("tapir", "SetLibraryPartScripts"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("libraryParts", "executionResults", ("FailedExecutionResult",)),
        reviewed="c81bb45aec6a259782ec",
    ),
    ("tapir", "SetLinkedPropertyObjectsOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithLinkedPropertyObjects", "executionResults", ("FailedExecutionResult",)),
        reviewed="06589d678de5f52d7646",
    ),
    ("tapir", "SetMEPPreferenceTableRows"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("rows", "executionResults", ("FailedExecutionResult",)),
        reviewed="a9d613d0904194771b78",
    ),
    ("tapir", "SetMEPRoutingParameters"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="f1eae4d6b9ea605439a9",
    ),
    ("tapir", "SetMarkerLibraryPartOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithMarkerLibraryPart", "executionResults", ("FailedExecutionResult",)),
        reviewed="b7a8615ebce835362ebd",
    ),
    ("tapir", "SetMarkerParametersOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithMarkerParameters", "executionResults", ("FailedExecutionResult",)),
        reviewed="f7ea363b75570ac96dca",
    ),
    ("tapir", "SetMarquee"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="2a6f6fd30c0b4c673ac1"
    ),
    ("tapir", "SetMasterLayoutContext"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="c511900a7ebb7a8d4622"
    ),
    ("tapir", "SetOpeningDefault"): CommandMetadata(SIZE_BASED, reviewed="4fd1e38f7b4369db50b3"),
    ("tapir", "SetOpeningDetails"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="3c7614cda539753d6da3",
    ),
    ("tapir", "SetOpeningFloorPlanParameters"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsWithFloorPlanParameters", "executionResults", ("FailedExecutionResult",)),
        reviewed="f7e6ae7082945cff39ad",
    ),
    ("tapir", "SetOpeningSymbolParameters"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults", ("FailedExecutionResult",)),
        reviewed="934615a57cce825fb53d",
    ),
    ("tapir", "SetPens"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("pens", "executionResults", ("FailedExecutionResult",)),
        reviewed="ba197bd8a7a39cc5880e",
    ),
    ("tapir", "SetPlaceSettings"): CommandMetadata(SIZE_BASED, reviewed="bd533466ebe86a67b967"),
    ("tapir", "SetProjectData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("values", "executionResults", ("FailedExecutionResult",)),
        reviewed="fcd44b13ece14008bc25",
    ),
    ("tapir", "SetProjectInfoField"): CommandMetadata(SIZE_BASED, reviewed="97c2b37d9c8613e8a34b"),
    ("tapir", "SetProjectNotes"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="bd826ee6053c87ed4afa"
    ),
    ("tapir", "SetProjectPreferences"): CommandMetadata(SIZE_BASED, reviewed="98e3db9f9f2d64904b83"),
    ("tapir", "SetPropertyValueOfAttributes"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="7a0f9ee018fce6c0529d"
    ),
    ("tapir", "SetPropertyValuesOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributePropertyValues", "executionResults", ("FailedExecutionResult",)),
        reviewed="a2dd97e5ed8efb017802",
    ),
    ("tapir", "SetPropertyValuesOfElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementDefaultPropertyValues", "executionResults", ("FailedExecutionResult",)),
        reviewed="4c84bb33c6548f5226be",
    ),
    ("tapir", "SetPropertyValuesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional(
            "elementPropertyValues",
            "executionResults",
            ("FailedExecutionResult",),
        ),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="5fc0e38ca3c0807d0f71",
    ),
    ("tapir", "SetRenovationStatusOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional(
            "elementsWithRenovationStatus",
            "executionResults",
            ("FailedExecutionResult",),
        ),
        summary_fields=("dryRun",),
        inline_if_true="dryRun",
        reviewed="5bce9debc8bb85a8db5f",
    ),
    ("tapir", "SetSectionsAndElevationsDetails"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithDetails", "executionResults", ("FailedExecutionResult",)),
        reviewed="cef56546158a8a595bcd",
    ),
    ("tapir", "SetStories"): CommandMetadata(
        SIZE_BASED,
        summary_fields=("success", "error", "dryRun"),
        reason="Returns the existing stories a real run would delete.",
        reviewed="1c0d30a05711731cc127",
    ),
    ("tapir", "SetStructureDisplay"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="2ce1d569069c6f01c48a"
    ),
    ("tapir", "SetSuspendGroupsMode"): CommandMetadata(SIZE_BASED, reviewed="05543c049aea900f4da1"),
    ("tapir", "SetURLReferencesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithURLReferences", "executionResults", ("FailedExecutionResult",)),
        reviewed="080cb52b0009f08dacca",
    ),
    ("tapir", "SetUserDataOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeIds", "executionResults", ("FailedExecutionResult",)),
        reviewed="f7280547cd92f6ab4ca2",
    ),
    ("tapir", "SetUserDataOfGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("groups", "executionResults", ("FailedExecutionResult",)),
        reviewed="c7acc1bf6c3085ed7a12",
    ),
    ("tapir", "SetViewOptions"): CommandMetadata(SIZE_BASED, reviewed="39f9bd01cc70cf528148"),
    ("tapir", "SetViewRotation"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIdsWithRotation", "executionResults", ("FailedExecutionResult",)),
        reviewed="ebd6087d54b3b2bae689",
    ),
    ("tapir", "SetViewSettings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIdsWithViewSettings", "executionResults", ("FailedExecutionResult",)),
        reviewed="df4757e6cee62c142ac3",
    ),
    ("tapir", "SetZoneLabelingSettings"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="090dee331db93e8131a3"
    ),
    ("tapir", "SetZoneStampOfDefaults"): CommandMetadata(SIZE_BASED, reviewed="9fcbf4ae625030fac622"),
    ("tapir", "SetZoom"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="23f638870d42ba0233fb"
    ),
    ("tapir", "ShowAlert"): CommandMetadata(SIZE_BASED, reviewed="37b64d41eb759a78bc65"),
    ("tapir", "ShowElementsIn3D"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="c42390208c5d27851f93"
    ),
    ("tapir", "ShowNotificationBubble"): CommandMetadata(SIZE_BASED, reviewed="22ed2e8c72849bc2507c"),
    ("tapir", "SolveStairBaseline"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("stairsData", "solutions", ("ErrorItem",)),
        reviewed="1533da759bfbd248819e",
    ),
    ("tapir", "SplitElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "results", ("ErrorItem",)),
        reviewed="6bcf40933cee65738c8e",
    ),
    ("tapir", "StoreModulData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("modulData", "executionResults", ("FailedExecutionResult",)),
        reviewed="e43ba818800738bccd6e",
    ),
    ("tapir", "StoreViewSettings"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="680118ed76a90290df51"
    ),
    ("tapir", "TeamworkReceive"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="13df1131025e45d828a0"
    ),
    ("tapir", "TeamworkSend"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="ccd57a4b6f4bad68ea27"
    ),
    ("tapir", "TransferMEPSettings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("targetElements", "executionResults", ("FailedExecutionResult",)),
        reviewed="8bd8ccb4837b484b20f4",
    ),
    ("tapir", "TriangulatePolygonsOfElements"): CommandMetadata(
        SIZE_BASED, positional=Positional("elements", "triangulations", ("ErrorItem",)), reviewed="01d61181b09cf28f2282"
    ),
    ("tapir", "TrimElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="9a04081e6f3278341685"
    ),
    ("tapir", "UngroupElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("groups", "executionResults", ("FailedExecutionResult",)),
        reviewed="934fc1f4b748faf969f0",
    ),
    ("tapir", "UnlinkElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("links", "executionResults", ("FailedExecutionResult",)),
        reviewed="32e072c592b9560cbc7e",
    ),
    ("tapir", "UnlockElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="308b9bf65a27e45e1919"
    ),
    ("tapir", "UnmergeElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementPairs", "executionResults", ("FailedExecutionResult",)),
        reviewed="74d54ef8a9d22e8f3ea5",
    ),
    ("tapir", "UpdateAnalyticalModel"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="67b26a19643e90fa556d"
    ),
    ("tapir", "UpdateClassificationItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationItems", "executionResults", ("FailedExecutionResult",)),
        reviewed="7619ff86b0c35f2e9d12",
    ),
    ("tapir", "UpdateClassificationSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationSystems", "executionResults", ("FailedExecutionResult",)),
        reviewed="2ef30eafaec4c80a3f68",
    ),
    ("tapir", "UpdateDrawings"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="e04c50193a84dcaabe21"
    ),
    ("tapir", "UpdateFavoritesFromElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favoritesFromElements", "executionResults", ("FailedExecutionResult",)),
        reviewed="9c9632ff5c9f335730a4",
    ),
    ("tapir", "UpdateHotlinks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkNodes", "executionResults", ("FailedExecutionResult",)),
        reviewed="e252ea340c61e9da38d6",
    ),
    ("tapir", "UpdateLibraryPartSections"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("sections", "executionResults", ("FailedExecutionResult",)),
        reviewed="b99ff58c36578c8233b6",
    ),
    ("tapir", "UpdatePropertyDefinitions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyDefinitions", "executionResults", ("FailedExecutionResult",)),
        reviewed="ecc71e3642c072f93d93",
    ),
    ("tapir", "UpdatePropertyGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyGroups", "executionResults", ("FailedExecutionResult",)),
        reviewed="07831b37208351ab9610",
    ),
    ("tapir", "UpdateZones"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="51586217f52ea859782b"
    ),
    ("tapir", "UploadLibrariesToBIMcloud"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("libraryPaths", "executionResults", ("FailedExecutionResult",)),
        reviewed="bc18723d6972843bf07d",
    ),
    ("tapir", "ZoomToElements"): CommandMetadata(
        SIZE_BASED, summary_fields=("success", "error"), reviewed="5aa3c4d73ea033aa2256"
    ),
    ("official", "CloneProjectMapItemToViewMap"): CommandMetadata(SIZE_BASED, reviewed="e70bb152ee251d23a112"),
    ("official", "CreateLayout"): CommandMetadata(SIZE_BASED, reviewed="a37c8ee8a19e50d53ef9"),
    ("official", "CreateLayoutSubset"): CommandMetadata(SIZE_BASED, reviewed="389cb71f5828908d575e"),
    ("official", "CreateViewMapFolder"): CommandMetadata(SIZE_BASED, reviewed="bf1a923c543c02db6c30"),
    ("official", "GetActivePenTables"): CommandMetadata(SIZE_BASED, reviewed="a9afea3199586013e661"),
    ("official", "GetAllClassificationSystems"): CommandMetadata(SIZE_BASED, reviewed="bebdf6222df3168d3a40"),
    ("official", "GetAllClassificationsInSystem"): CommandMetadata(SIZE_BASED, reviewed="15679ba11dc203f5a5ba"),
    ("official", "GetAllPropertyGroupIds"): CommandMetadata(
        HANDLE_PREFERRED, count_field="propertyGroupIds", reviewed="78f12fc254e2a7b00071"
    ),
    ("official", "GetAllPropertyIds"): CommandMetadata(
        HANDLE_PREFERRED, count_field="propertyIds", reviewed="471eec16ed4e6c48bdac"
    ),
    ("official", "GetAllPropertyIdsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "propertyIdsOfElements", ("ErrorItem",)),
        reviewed="cc4fef9b2340bb0215d9",
    ),
    ("official", "GetAllPropertyNames"): CommandMetadata(
        SIZE_BASED, count_field="properties", reviewed="2e6f60c1164a11f6c756"
    ),
    ("official", "GetAttributeFolderStructure"): CommandMetadata(SIZE_BASED, reviewed="115c415bd0198959e9ac"),
    ("official", "GetAttributeFolders"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeFolderIds", "attributeFolders", ("ErrorItem",)),
        reviewed="9a149f69c8e03120cdb9",
    ),
    ("official", "GetAttributesIndices"): CommandMetadata(
        SIZE_BASED,
        count_field="attributeIndicesAndGuids",
        outcome_lists=(OutcomeList("attributeIndicesAndGuids", ("ErrorItem",)),),
        reason="Index and GUID pairs help translate attribute identifiers. Order not documented, and the Archicad used for testing lacks the command.",
        reviewed="fcc92ced6af7075349fa",
    ),
    ("official", "GetBuiltInContainerNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItems", ("ErrorItem",)),
        reviewed="afcd1bb7518e9e7076ea",
    ),
    ("official", "GetClassificationItemAvailability"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("classificationItemIds", "classificationItemAvailabilityList", ("ErrorItem",)),
        reviewed="66bdffb8e5662422b1d8",
    ),
    ("official", "GetClassificationSystemIds"): CommandMetadata(
        HANDLE_PREFERRED, count_field="classificationSystemIds", reviewed="60baaf6f3499e7071455"
    ),
    ("official", "GetClassificationSystems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("classificationSystemIds", "classificationSystems", ("ErrorItem",)),
        reviewed="14cd7ac2c7433c3006ef",
    ),
    ("official", "GetComponentsOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "componentsOfElements", ("ErrorItem",)),
        reviewed="06338aec405a4fb5a928",
    ),
    ("official", "GetCompositeAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "attributes", ("ErrorItem",)),
        reviewed="d789f8c4daa0c046bfbf",
    ),
    ("official", "GetDetailNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItems", ("ErrorItem",)),
        reviewed="ada8e3afb25066d850bc",
    ),
    ("official", "GetDetailsOfClassificationItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("classificationItemIds", "classificationItems", ("ErrorItem",)),
        reviewed="31dedd030e6cae918bbb",
    ),
    ("official", "GetDetailsOfProperties"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("properties", "propertyDefinitions", ("ErrorItem",)),
        reviewed="155fe4656e560a9e49e4",
    ),
    ("official", "GetDocument3DNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItems", ("ErrorItem",)),
        reviewed="db7f2ade6070a57ecd07",
    ),
    ("official", "GetElementsRelatedToZones"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("zones", "elementsRelatedToZones", ("ErrorItem",)),
        reviewed="068c96decf2c73f258d8",
    ),
    ("official", "GetElevationNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItems", ("ErrorItem",)),
        reviewed="8a4348f5dcbaf2367b1b",
    ),
    ("official", "GetFillAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "attributes", ("ErrorItem",)),
        reviewed="75ebf9cf94f66b7b7e98",
    ),
    ("official", "GetInteriorElevationNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItems", ("ErrorItem",)),
        reviewed="0af706b0d81bca5a737a",
    ),
    ("official", "GetLayerAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "attributes", ("ErrorItem",)),
        reviewed="c0150152b3a228385be5",
    ),
    ("official", "GetLayoutSettings"): CommandMetadata(SIZE_BASED, reviewed="e18dd61605cfaa9f62f2"),
    ("official", "GetLineAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "attributes", ("ErrorItem",)),
        reviewed="d11a549f2fb5ac172de8",
    ),
    ("official", "GetNavigatorItemsType"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItemIdAndTypeList", ("ErrorItem",)),
        reviewed="80c9c1130a5af1770d2e",
    ),
    ("official", "GetPenTableAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "attributes", ("ErrorItem",)),
        reviewed="1ade3d6247fd47844a9b",
    ),
    ("official", "GetProductInfo"): CommandMetadata(SIZE_BASED, reviewed="27236b521c9fcd5512f9"),
    ("official", "GetProfileAttributePreview"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "previewImages", ("ErrorItem",)),
        reviewed="36ea5d031469adf86b1b",
    ),
    ("official", "GetPropertyDefinitionAvailability"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("propertyIds", "propertyDefinitionAvailabilityList", ("ErrorItem",)),
        reviewed="231bd7afa3348fce38dc",
    ),
    ("official", "GetPropertyGroups"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("propertyGroupIds", "propertyGroups", ("ErrorItem",)),
        reviewed="4034acd25feff679e9f4",
    ),
    ("official", "GetPropertyIds"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("properties", "properties", ("ErrorItem",)),
        reviewed="9b908a47d07ce1889863",
    ),
    ("official", "GetPublisherSetNames"): CommandMetadata(SIZE_BASED, reviewed="9a0708ae751d2ac9de19"),
    ("official", "GetSectionNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItems", ("ErrorItem",)),
        reviewed="7fae98426114b1c3198f",
    ),
    ("official", "GetStoryNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItems", ("ErrorItem",)),
        reviewed="a8aed15639190177b495",
    ),
    ("official", "GetTypesOfElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "typesOfElements", ("ErrorItem",)),
        reviewed="b365fa52884fcc422824",
    ),
    ("official", "GetWorksheetNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("navigatorItemIds", "navigatorItems", ("ErrorItem",)),
        reviewed="072984276a29f5921a88",
    ),
    ("official", "GetZoneCategoryAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeIds", "attributes", ("ErrorItem",)),
        reviewed="5b732c08c04e6ea028b8",
    ),
    ("official", "IsAddOnCommandAvailable"): CommandMetadata(SIZE_BASED, reviewed="b89b0a8a0b35e73808b5"),
    ("official", "MoveNavigatorItem"): CommandMetadata(SIZE_BASED, reviewed="e9c50b5ffe6abd72721d"),
    ("official", "RenameAttributeFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults", ("FailedExecutionResult",)),),
        reason="Order not documented and not tested: the command changes the project.",
        reviewed="326889388859ca3e0e5c",
    ),
    ("official", "SetLayoutSettings"): CommandMetadata(SIZE_BASED, reviewed="709c3e769a4a191ee8bf"),
}
