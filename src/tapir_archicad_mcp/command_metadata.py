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
    ("custom", "QueryElements"): CommandMetadata(HANDLE_PREFERRED, only_reads=True, reason="Returns matching IDs."),
    ("custom", "MenuAction"): CommandMetadata(
        SIZE_BASED, reason="Every instance-specific menu_<id> runs one action or toggle; its small status is inline."
    ),
    ("tapir", "ActivateDesignOptionsInCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionsToActivate", "executionResults"),
        reviewed="318a17017739f7b93ae5",
    ),
    ("tapir", "ActivateLayerCombination"): CommandMetadata(SIZE_BASED, reviewed="d8ddde7a2f0183d49a43"),
    ("tapir", "AddCommentToIssue"): CommandMetadata(SIZE_BASED, reviewed="9b5f0660ca6d150574c4"),
    ("tapir", "AddFilesToEmbeddedLibrary"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("files", "executionResults"),
        reviewed="4cfbfe74e0ac9b713565",
    ),
    ("tapir", "AddLibraries"): CommandMetadata(SIZE_BASED, reviewed="30fb6f4b1e1f34325937"),
    ("tapir", "AddLoadCasesToLoadCombination"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadFactors", "executionResults"),
        reviewed="c019af947d4ce2e71007",
    ),
    ("tapir", "AddMEPPreferenceTableRows"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("rows", "executionResults"),
        reviewed="6f56e0daca9a2a68bdd4",
    ),
    ("tapir", "AddPropertyToAttributes"): CommandMetadata(SIZE_BASED, reviewed="f60a576be92916bd8835"),
    ("tapir", "AlignElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="4f3f533ecf650b54edb3",
    ),
    ("tapir", "ApplyFavoriteToToolDefault"): CommandMetadata(SIZE_BASED, reviewed="4cf3e2a1c979c5bbcd4a"),
    ("tapir", "ApplyFavoritesToElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favorites", "executionResults"),
        reviewed="04f2b815c92a7f244633",
    ),
    ("tapir", "ApplyFavoritesToElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reason="Results follow elements; with favoritesToApply they follow that list instead, and with a filter the elements found.",
        reviewed="179b7be5f504169e7ac1",
    ),
    ("tapir", "AttachElementsToIssue"): CommandMetadata(SIZE_BASED, reviewed="d0932431ad64de769c91"),
    ("tapir", "BreakHotlinkNodes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkNodes", "executionResults"),
        reviewed="18b9a264d9adb0810382",
    ),
    ("tapir", "CalculateSunPosition"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="09991e6d2a05b6338e1a"),
    ("tapir", "CanMoveElementsToDesignOptions"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "canMoveElements"),
        reviewed="df8e4ae0069e77cd605f",
    ),
    ("tapir", "CaptureElementState"): CommandMetadata(SIZE_BASED, reviewed="7dd67f451dd866c51022"),
    ("tapir", "Change3DStyles"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("styles", "executionResults"),
        reviewed="ba3c2a9d8e8e22aef0eb",
    ),
    ("tapir", "ChangeAddOnViewpoints"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("viewpoints", "executionResults"),
        reviewed="d10791191572b4213503",
    ),
    ("tapir", "ChangeDrawingLink"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("drawingsWithNewLinks", "elements"),
        reviewed="e4855461b3013c30822f",
    ),
    ("tapir", "ChangeFavorite"): CommandMetadata(SIZE_BASED, reviewed="17da1b12aa37278bf466"),
    ("tapir", "ChangeHotlinkInstances"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkInstances", "executionResults"),
        reviewed="3d631cd72b945b128db2",
    ),
    ("tapir", "ChangeHotlinkNodes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkNodes", "executionResults"),
        reviewed="bb0bd9d74e29fb41a6f2",
    ),
    ("tapir", "ChangeLayoutSubsetSettings"): CommandMetadata(
        SIZE_BASED, positional=Positional("subsets", "subsets"), reviewed="519ae84ac1082d98a9fe"
    ),
    ("tapir", "ChangeLibraryPartOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithLibraryPart", "executionResults"),
        reviewed="065697a5ebc883bc9de4",
    ),
    ("tapir", "ChangeSelectionOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(
            OutcomeList("executionResultsOfAddToSelection"),
            OutcomeList("executionResultsOfRemoveFromSelection"),
        ),
        reason="Separate additions and removals yield independent outcome lists.",
        reviewed="da1e132622969924e95e",
    ),
    ("tapir", "ChangeTextContent"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("contentChanges", "executionResults"),
        reviewed="2951878e2aeddadd9fbc",
    ),
    ("tapir", "ChangeWindow"): CommandMetadata(SIZE_BASED, reviewed="714d328191faed2e51f3"),
    ("tapir", "CheckLibraries"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="0f9011fc61274eeb1e2f"),
    ("tapir", "CheckMEPPortConnectability"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("portPairs", "results"),
        reviewed="0cc0f556724cbfb1ea5d",
    ),
    ("tapir", "CheckPropertyValues"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("propertyValues", "results"),
        reviewed="b6b6b34ea17e3d2b553d",
    ),
    ("tapir", "CloseWindows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("windows", "executionResults"),
        reviewed="3167b412a10b66a581d5",
    ),
    ("tapir", "CompareLibraryPartUnIds"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="251b5fe275f675de6df8"),
    ("tapir", "ConnectMEPElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("connectionsData", "connectionResults"),
        reviewed="12441e0b4cb0f18d08d8",
    ),
    ("tapir", "ConnectToElectricalCircuits"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("connectionsData", "executionResults"),
        reviewed="7b7551051f5d7aaa4dde",
    ),
    ("tapir", "ConsolidateFills"): CommandMetadata(SIZE_BASED, reviewed="33af88038acea6c2fac9"),
    ("tapir", "ConsolidateLines"): CommandMetadata(SIZE_BASED, reviewed="3caff66a564d72b01d75"),
    ("tapir", "ConvertAnalyticalLinksToNonShortest"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "links"),
        reviewed="cb7d912976c206b08ae8",
    ),
    ("tapir", "ConvertImages"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("images", "images"), reviewed="3a4193570547910626f4"
    ),
    ("tapir", "ConvertRevealOffsets"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("openings", "revealOffsets"), reviewed="6a9150f72c7cfd954a54"
    ),
    ("tapir", "ConvertUnitValues"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("values", "convertedValues"), reviewed="e3c72b7fdba47e3aa3aa"
    ),
    ("tapir", "CopyElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "copies"),
        reviewed="78519a790c01bcd55abb",
    ),
    ("tapir", "CopyElementsToDatabase"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "elements"),
        reviewed="bd068dab5f020c2cb776",
    ),
    ("tapir", "CopyFilesIntoEmbeddedLibrary"): CommandMetadata(SIZE_BASED, reviewed="958dbde8d2431d2a76c6"),
    ("tapir", "CopyLibraryParts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts"),
        reviewed="a69932818f33bdd2aa4f",
    ),
    ("tapir", "Create3DDocuments"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("documentsData", "databases"),
        reviewed="50476a29ce7eb84fc754",
    ),
    ("tapir", "Create3DStyles"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("styles", "executionResults"),
        reviewed="725ee3be86941da4b0c7",
    ),
    ("tapir", "CreateAddOnViewpoints"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("viewpoints", "viewpoints"),
        reviewed="d8d29cb671c429ba3b31",
    ),
    ("tapir", "CreateAnalyticalLinks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("links", "elements"),
        reviewed="fd34405de7fd78a67190",
    ),
    ("tapir", "CreateAnalyticalLoadCases"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadCases", "loadCaseIds"),
        reviewed="6b323e2bb2201d7d1ea3",
    ),
    ("tapir", "CreateAnalyticalLoadCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadCombinations", "loadCombinationIds"),
        reviewed="9e03fc3876e46f3d3216",
    ),
    ("tapir", "CreateAnalyticalLoadGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadGroups", "loadGroupIds"),
        reviewed="7966899ce640b8a194a3",
    ),
    ("tapir", "CreateAnalyticalLoads"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loads", "elements"),
        reviewed="04cf249e63a10c2bc766",
    ),
    ("tapir", "CreateAnalyticalSupports"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("supports", "elements"),
        reviewed="c45bdbf9c95ac085823d",
    ),
    ("tapir", "CreateAngleDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("angleDimensionsData", "elements"),
        reviewed="16f6a6b7a3d283fdcad6",
    ),
    ("tapir", "CreateArcs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("arcsData", "elements"),
        reviewed="9a701599ffe29a4ad3f1",
    ),
    ("tapir", "CreateAssociativeDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("dimensionsData", "elements"),
        reviewed="3ab4a728416a761ec86e",
    ),
    ("tapir", "CreateAssociativeDimensionsOnSection"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("dimensionsData", "elements"),
        reviewed="bc707c698564a0ffa8a1",
    ),
    ("tapir", "CreateAttributeFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeFolders", "executionResults"),
        reviewed="ea51a42116f7c97473c3",
    ),
    ("tapir", "CreateBeams"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("beamsData", "elements"),
        reviewed="c6ba332c7ef67c1cccee",
    ),
    ("tapir", "CreateBuildingMaterials"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("buildingMaterialDataArray", "attributeIds"),
        reviewed="bcb48e180116d4417ec4",
    ),
    ("tapir", "CreateCameraSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("cameraSets", "elements"),
        reviewed="f338ad1179ffa5a88282",
    ),
    ("tapir", "CreateCameras"): CommandMetadata(
        HANDLE_PREFERRED, positional=Positional("cameras", "elements"), reviewed="b9550633ec41ca87ac06"
    ),
    ("tapir", "CreateChangeMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("changeMarkersData", "elements"),
        reviewed="52af8e274931fa1ed628",
    ),
    ("tapir", "CreateCircles"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("circlesData", "elements"),
        reviewed="270c0d999a3ffe07d81e",
    ),
    ("tapir", "CreateClassificationItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("newClassificationItems", "executionResults"),
        outcome_lists=(OutcomeList("classificationItemIds", follows_input=True),),
        reason="classificationItemIds has the same order; an item whose children failed is an error only in executionResults.",
        reviewed="c8074dba83d1a8a9cbdc",
    ),
    ("tapir", "CreateClassificationSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationSystemsWithItems", "executionResults"),
        outcome_lists=(OutcomeList("classificationSystemIds", follows_input=True),),
        reason="classificationSystemIds has the same order; a system whose items failed is an error only in executionResults.",
        reviewed="7e79c9a08e66423c0fca",
    ),
    ("tapir", "CreateColumns"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("columnsData", "elements"),
        reviewed="1b06a10a6b82b102c01c",
    ),
    ("tapir", "CreateComposites"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("compositeDataArray", "attributeIds"),
        reviewed="0eec3b92155e48ca5ffd",
    ),
    ("tapir", "CreateCurtainWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("curtainWallsData", "elements"),
        reviewed="f325a276a88862ef097e",
    ),
    ("tapir", "CreateDesignOptionCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionCombinations", "designOptionCombinationIdsOrErrors"),
        reviewed="f678bb9cb1b40ee2faa2",
    ),
    ("tapir", "CreateDesignOptionSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionSets", "executionResults"),
        reviewed="f6daf46088c13f42486d",
    ),
    ("tapir", "CreateDesignOptions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptions", "designOptionIdsOrErrors"),
        reviewed="360cad2d718a59dd822b",
    ),
    ("tapir", "CreateDetailMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("detailMarkersData", "elements"),
        reviewed="240cf07274290a539b0a",
    ),
    ("tapir", "CreateDetails"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("detailsData", "databases"),
        reviewed="10f43acde8c5fa7fc5f2",
    ),
    ("tapir", "CreateDoors"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("doorsData", "elements"),
        reviewed="e43fca4eff95b131231b",
    ),
    ("tapir", "CreateDrawings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("drawingsData", "elements"),
        reviewed="18290f416b74bdbd0606",
    ),
    ("tapir", "CreateElectricalCircuits"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalCircuitsData", "elements"),
        reviewed="dd6d347b765ec6774469",
    ),
    ("tapir", "CreateElectricalDevices"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalDevicesData", "elements"),
        reviewed="3a69a895e6e18fe12e57",
    ),
    ("tapir", "CreateElectricalPanels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalPanelsData", "elements"),
        reviewed="0fecfb51da2f3552264f",
    ),
    ("tapir", "CreateElementSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementSets", "elementSets"),
        reviewed="0d05ec6c96023d186101",
    ),
    ("tapir", "CreateElementsFromAnalyticalMembers"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("members", "elements"),
        reviewed="1022cb18d71163f647b1",
    ),
    ("tapir", "CreateElevations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elevationsData", "elements"),
        reviewed="6307cca251dbcde22743",
    ),
    ("tapir", "CreateFavorite"): CommandMetadata(
        SIZE_BASED,
        reason="folder is one path, not a list of items.",
        reviewed="d671ff1d3dd4e3bb7d9c",
    ),
    ("tapir", "CreateFavoriteFolder"): CommandMetadata(SIZE_BASED, reviewed="940de8ef37fec52a496b"),
    ("tapir", "CreateFavoritesFromElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favoritesFromElements", "executionResults"),
        reviewed="b022c70cf2a46de4a53f",
    ),
    ("tapir", "CreateFills"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("fillDataArray", "attributeIds"),
        reviewed="241ce2416a62f748f906",
    ),
    ("tapir", "CreateFolderInEmbeddedLibrary"): CommandMetadata(SIZE_BASED, reviewed="f39f05e3be2975bbcf8b"),
    ("tapir", "CreateGraphicOverrideCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideCombinations", "graphicOverrideCombinationIds"),
        reviewed="5eabe61fa055a36cf211",
    ),
    ("tapir", "CreateGraphicOverrideRuleGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("ruleGroupNames", "executionResults"),
        reviewed="161ab0ff3bb970dcc977",
    ),
    ("tapir", "CreateGraphicOverrideRules"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRules", "graphicOverrideRuleIds"),
        reviewed="52bec8745e9ffae98ce2",
    ),
    ("tapir", "CreateGridElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("gridElements", "elements"),
        reason="The index at the start of a warning counts the sent grid elements, without skipped rows.",
        reviewed="aafb28ec452fd9218e78",
    ),
    ("tapir", "CreateGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementGroups", "groupGuids"),
        reviewed="2989020629b53e22fd76",
    ),
    ("tapir", "CreateHatches"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hatchesData", "elements"),
        reviewed="782594d9591e42da0485",
    ),
    ("tapir", "CreateHotlinkInstances"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkInstances", "elements"),
        reviewed="da730e46a81ed39e5cde",
    ),
    ("tapir", "CreateHotlinkNodes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("hotlinkNodes", "hotlinkNodes"),
        reviewed="6f76226d477ac9727075",
    ),
    ("tapir", "CreateHotspots"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotspotsData", "elements"),
        reviewed="17c1ddd348bd0c8dcfe9",
    ),
    ("tapir", "CreateInteriorElevations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("interiorElevationsData", "elements"),
        reviewed="f2367e44754adfb36d1e",
    ),
    ("tapir", "CreateIssue"): CommandMetadata(SIZE_BASED, reviewed="b76fb78a11fae9e23c64"),
    ("tapir", "CreateKeynoteFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("foldersData", "keynoteFolderIdsOrErrors"),
        reviewed="3f8b852cf8e3c1938ab2",
    ),
    ("tapir", "CreateKeynoteItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("itemsData", "keynoteItemIdsOrErrors"),
        reviewed="e0866547bae59d24dc67",
    ),
    ("tapir", "CreateKeynoteLabels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("labelsData", "elements"),
        reviewed="ce0c7b787fece6de36c3",
    ),
    ("tapir", "CreateLabels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("labelsData", "elements"),
        reviewed="42f5b3f95f6c88d2b381",
    ),
    ("tapir", "CreateLamps"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("lampsData", "elements"),
        reviewed="19da368059dfc93c837a",
    ),
    ("tapir", "CreateLayerCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layerCombinationDataArray", "attributeIds"),
        reviewed="04750a5dd0a54019f8e6",
    ),
    ("tapir", "CreateLayers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layerDataArray", "attributeIds"),
        reviewed="ff16e59b11128b489fe5",
    ),
    ("tapir", "CreateLayout"): CommandMetadata(
        HANDLE_PREFERRED, positional=Positional("layoutsData", "databases"), reviewed="c6bbf320891f4bd605a6"
    ),
    ("tapir", "CreateLevelDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("levelDimensionsData", "elements"),
        reviewed="a1fce1b7e0477feebce2",
    ),
    ("tapir", "CreateLibraryPart"): CommandMetadata(SIZE_BASED, reviewed="6681c86af9a85fcba30c"),
    ("tapir", "CreateLibraryPartFromElements"): CommandMetadata(SIZE_BASED, reviewed="4fbfc9b5826d55c2f255"),
    ("tapir", "CreateLibraryParts"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("libraryParts", "libraryParts"),
        reviewed="97173229d935fec553d0",
    ),
    ("tapir", "CreateLineElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("linesData", "elements"),
        reviewed="bb194fc82c6c0a956001",
    ),
    ("tapir", "CreateLines"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("lineDataArray", "attributeIds"),
        reviewed="9e22560770c6cf54340a",
    ),
    ("tapir", "CreateMEPElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsData", "elements"),
        reviewed="0691ee0bf624ba2d2b4b",
    ),
    ("tapir", "CreateMEPFlexibleSegments"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("flexibleSegmentsData", "elements"),
        reviewed="79daa18003325ac30add",
    ),
    ("tapir", "CreateMEPPhysicalSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("physicalSystemsData", "physicalSystems"),
        reviewed="6b9eb2a6dca90048bc52",
    ),
    ("tapir", "CreateMEPPreferenceTables"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("tables", "executionResults"),
        reviewed="2e4a342368da68a2a0bb",
    ),
    ("tapir", "CreateMEPRoutingElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("routingElementsData", "elements"),
        reviewed="f1e8f54df46c4b1d54c7",
    ),
    ("tapir", "CreateMEPSystemGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("systemGroupsData", "systemGroups"),
        reviewed="fd4f8da8a6f5dedb3d87",
    ),
    ("tapir", "CreateMEPSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("mepSystemDataArray", "attributeIds"),
        reviewed="2dee8972be069eca175f",
    ),
    ("tapir", "CreateMEPTakeOffs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("takeOffsData", "elements"),
        reviewed="93cb4dd1dcfd4b69e93d",
    ),
    ("tapir", "CreateMeshes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("meshesData", "elements"),
        reviewed="a957c9ac24fcb0e5860e",
    ),
    ("tapir", "CreateMorphs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("morphsData", "elements"),
        reviewed="4eb51660e0fa615c76ff",
    ),
    ("tapir", "CreateObjects"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("objectsData", "elements"),
        reviewed="7d5449c6c79837c46f45",
    ),
    ("tapir", "CreateOpenings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsData", "elements"),
        reviewed="4e022f081ff8d1539f41",
    ),
    ("tapir", "CreatePenTables"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("penTableDataArray", "attributeIds"),
        reviewed="4ba56a8423667360ebbd",
    ),
    ("tapir", "CreatePictures"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("picturesData", "elements"),
        reviewed="6fb9d03552aa5b566795",
    ),
    ("tapir", "CreatePolylines"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("polylinesData", "elements"),
        reviewed="532d5d582ee99ca7ce18",
    ),
    ("tapir", "CreateProfiles"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("profileDataArray", "attributeIds"),
        reviewed="12f7bb0c13085e870960",
    ),
    ("tapir", "CreateProjectInfoFields"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("projectInfoFields", "fields"),
        reviewed="38f7703a40c6b7a5a593",
    ),
    ("tapir", "CreateProjectInfoGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoGroups", "projectInfoGroupIdsOrErrors"),
        reviewed="df8bef0bcce65c8f3ac8",
    ),
    ("tapir", "CreatePropertyDefinitions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyDefinitions", "propertyIds"),
        reviewed="d2611f54771c4d8d5411",
    ),
    ("tapir", "CreatePropertyGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyGroups", "propertyGroupIds"),
        reviewed="68bb79a041aa955d61fe",
    ),
    ("tapir", "CreateRadialDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("radialDimensionsData", "elements"),
        reviewed="439c7e35ca6da8e2f0d2",
    ),
    ("tapir", "CreateRailings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("railingsData", "elements"),
        reviewed="32df658936aa0554d81c",
    ),
    ("tapir", "CreateRailingsFromPolyline"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("railingsData", "elements"),
        reviewed="9497406be6a58d78fe07",
    ),
    ("tapir", "CreateRoofs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("roofsData", "elements"),
        reviewed="0b8e2eaa15137626ee54",
    ),
    ("tapir", "CreateSections"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("sectionsData", "elements"),
        reviewed="b1c6b29a0a1574fd7c6f",
    ),
    ("tapir", "CreateShells"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("shellsData", "elements"),
        reviewed="2aebfa1126620880e859",
    ),
    ("tapir", "CreateSkylights"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("skylightsData", "elements"),
        reviewed="2c51680fa581aad72daa",
    ),
    ("tapir", "CreateSlabs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("slabsData", "elements"),
        reviewed="c3837f22eabfece5404a",
    ),
    ("tapir", "CreateSolidElementLinks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("solidLinks", "executionResults"),
        reviewed="aceeec0a0fd80433d50c",
    ),
    ("tapir", "CreateSolidOperations"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("operations", "results"),
        reviewed="cf809d976557500cc008",
    ),
    ("tapir", "CreateSplines"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("splinesData", "elements"),
        reviewed="19b630291cff8d058f32",
    ),
    ("tapir", "CreateStairs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("stairsData", "elements"),
        reviewed="d38820075b677d2d7204",
    ),
    ("tapir", "CreateSurfaces"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("surfaceDataArray", "attributeIds"),
        reviewed="a724a6fc1d7a293fddfe",
    ),
    ("tapir", "CreateTexts"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("textsData", "elements"),
        reviewed="c75b03044ae6167175a2",
    ),
    ("tapir", "CreateViewsInViewMap"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("viewsData", "navigatorItems"),
        reviewed="8e955c660b70119e305b",
    ),
    ("tapir", "CreateWallEnds"): CommandMetadata(
        HANDLE_PREFERRED, positional=Positional("wallEndsData", "elements"), reviewed="daec95281dc212d108ac"
    ),
    ("tapir", "CreateWallThicknessDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("dimensionsData", "elements"),
        reviewed="fe3730b2001779737b58",
    ),
    ("tapir", "CreateWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("wallsData", "elements"),
        reviewed="fbb30ac7091559991a59",
    ),
    ("tapir", "CreateWindows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("windowsData", "elements"),
        reviewed="1d6f3549bea7c7ec465c",
    ),
    ("tapir", "CreateWorksheetMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("worksheetMarkersData", "elements"),
        reviewed="4f5e68e730eee6c95d62",
    ),
    ("tapir", "CreateWorksheets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("worksheetsData", "databases"),
        reviewed="5ca321c7ee63cfd3e2aa",
    ),
    ("tapir", "CreateZoneCategories"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("zoneCategoryDataArray", "attributeIds"),
        reviewed="4de181741a1f9d6c9ccb",
    ),
    ("tapir", "CreateZones"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("zonesData", "elements"),
        reviewed="872dbadc0424cec54af1",
    ),
    ("tapir", "DeactivateDesignOptionsInCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("deactivatedDesignOptionsInCombinations", "executionResults"),
        reviewed="402fed3bd273fa175380",
    ),
    ("tapir", "DeleteAnalyticalLoadCases"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadCaseIds", "executionResults"),
        reviewed="83b67d3eac46ccddda09",
    ),
    ("tapir", "DeleteAnalyticalLoadCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadCombinationIds", "executionResults"),
        reviewed="6a723fb7b5b06b47a21e",
    ),
    ("tapir", "DeleteAnalyticalLoadGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("loadGroupIds", "executionResults"),
        reviewed="f61641ee474f14b9c519",
    ),
    ("tapir", "DeleteAndReplaceAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributes", "attributes"),
        reviewed="d6b05b5b4e868621c1ed",
    ),
    ("tapir", "DeleteAttributeFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeFolders", "executionResults"),
        inline_if_true="dryRun",
        reviewed="5a203a76f80cf5f70c85",
    ),
    ("tapir", "DeleteAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributesToDelete", "executionResults"),
        inline_if_true="dryRun",
        reviewed="744d69b4bb9b19a460f2",
    ),
    ("tapir", "DeleteClassificationItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationItemIds", "executionResults"),
        inline_if_true="dryRun",
        reviewed="5f33d5a117bb2a80f0f6",
    ),
    ("tapir", "DeleteClassificationSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationSystemIds", "executionResults"),
        inline_if_true="dryRun",
        reviewed="738609b1022df7d613b7",
    ),
    ("tapir", "DeleteDesignOptionCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionCombinations", "executionResults"),
        reviewed="0d14b86d708a29f3bd6e",
    ),
    ("tapir", "DeleteDesignOptionSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionSets", "executionResults"),
        reviewed="fc9422b6a9effa7ea8e8",
    ),
    ("tapir", "DeleteDesignOptions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptions", "executionResults"),
        reviewed="d8cfe746f42ce89d08ad",
    ),
    ("tapir", "DeleteElectricalCircuits"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalCircuits", "executionResults"),
        reviewed="95c99d132826629b27c0",
    ),
    ("tapir", "DeleteElementSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementSets", "executionResults"),
        inline_if_true="dryRun",
        reviewed="cc2835624e3c03f94114",
    ),
    ("tapir", "DeleteElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        inline_if_true="dryRun",
        reviewed="381c3df9d0e299bd3e93",
    ),
    ("tapir", "DeleteEmbeddedLibraryItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("embeddedLibraryItems", "executionResults"),
        reviewed="9b5fec27444bec2fe792",
    ),
    ("tapir", "DeleteFavoriteFolder"): CommandMetadata(SIZE_BASED, reviewed="9bc61c6d3428032cf36d"),
    ("tapir", "DeleteFavorites"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favorites", "executionResults"),
        reviewed="20ce8ed8d55559328c3e",
    ),
    ("tapir", "DeleteFavoritesWithManager"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favorites", "executionResults"),
        reviewed="0bc6a1781c6c831cd937",
    ),
    ("tapir", "DeleteGhostRecords"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("databases", "executionResults"),
        reviewed="f151284b28210bda4a09",
    ),
    ("tapir", "DeleteGraphicOverrideCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideCombinationIds", "executionResults"),
        reviewed="448fca15c618a2b67a4b",
    ),
    ("tapir", "DeleteGraphicOverrideRuleGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("ruleGroupNames", "executionResults"),
        reviewed="4ecbfc2854cc490d0500",
    ),
    ("tapir", "DeleteGraphicOverrideRules"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRuleIds", "executionResults"),
        reviewed="19299656d8763dd7f720",
    ),
    ("tapir", "DeleteHotlinkNodes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("hotlinkNodes", "executionResults"),
        reviewed="c929128aae029b78ae0a",
    ),
    ("tapir", "DeleteIssue"): CommandMetadata(SIZE_BASED, reviewed="5e21ca1e813f2f6664fc"),
    ("tapir", "DeleteKeynoteFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("keynoteFolderIds", "executionResults"),
        reviewed="7b7c5d9ab82d011f494f",
    ),
    ("tapir", "DeleteKeynoteItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("keynoteItemIds", "executionResults"),
        reviewed="9341cff7e4986586118b",
    ),
    ("tapir", "DeleteMEPPhysicalSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("physicalSystems", "executionResults"),
        reviewed="a0463a36b45d02e885d6",
    ),
    ("tapir", "DeleteMEPPreferenceTableRows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("keys", "executionResults"),
        reviewed="7eb11c4573292cf31f09",
    ),
    ("tapir", "DeleteModulData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("names", "executionResults"),
        reviewed="6c3c94342ca2dcbdc864",
    ),
    ("tapir", "DeleteNavigatorItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIds", "executionResults"),
        reviewed="ab443bdfa3d4920f9284",
    ),
    ("tapir", "DeleteProjectData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("names", "executionResults"),
        reviewed="f157d402b072363e4de9",
    ),
    ("tapir", "DeleteProjectInfoFields"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults"),),
        reason="Two input lists answered in one list: projectInfoIds first, then projectInfoFieldIds.",
        reviewed="299348b578c71e486d63",
    ),
    ("tapir", "DeleteProjectInfoGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoGroups", "executionResults"),
        reviewed="58426712142dba4a5585",
    ),
    ("tapir", "DeletePropertyDefinitions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyIds", "executionResults"),
        inline_if_true="dryRun",
        reviewed="db9b7cb7b0c2693b9c96",
    ),
    ("tapir", "DeletePropertyGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyGroupIds", "executionResults"),
        inline_if_true="dryRun",
        reviewed="4a9f4afa4f3e9f845543",
    ),
    ("tapir", "DeleteSelectedElements"): CommandMetadata(
        HANDLE_PREFERRED,
        inline_if_true="dryRun",
        reviewed="11f2d1a44612515161d3",
    ),
    ("tapir", "DeleteStory"): CommandMetadata(SIZE_BASED, reviewed="7cb9d56f8436bfe46839"),
    ("tapir", "DeleteUserDataOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeIds", "executionResults"),
        inline_if_true="dryRun",
        reviewed="e313a59bc05197861c68",
    ),
    ("tapir", "DeleteUserDataOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        inline_if_true="dryRun",
        reviewed="efbe4f10c1a3bd94c75a",
    ),
    ("tapir", "DeselectAll"): CommandMetadata(SIZE_BASED, reviewed="65a0766daf4bf48a2291"),
    ("tapir", "DetachElementsFromIssue"): CommandMetadata(SIZE_BASED, reviewed="235b48be234a01e4067a"),
    ("tapir", "DistributeElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="db904f4f7cf73d239812",
    ),
    ("tapir", "DuplicateAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributes", "attributeIds"),
        reviewed="85c275d827677dddd5ba",
    ),
    ("tapir", "DuplicateDesignOptionCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionCombinations", "designOptionCombinationIdsOrErrors"),
        reviewed="26ee3e139ade370fa18b",
    ),
    ("tapir", "EditHierarchicalElement"): CommandMetadata(SIZE_BASED, reviewed="b3b098329c35ef0a7cc8"),
    ("tapir", "ElevateElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithElevations", "executionResults"),
        reviewed="9c40d436d76ffa8c7567",
    ),
    ("tapir", "ExecuteCommands"): CommandMetadata(
        SIZE_BASED,
        reason="results stops at the failing command, so it does not align with commands; each response has its own command's shape.",
        reviewed="8a024582f2f8a9a56c74",
    ),
    ("tapir", "ExportFavorites"): CommandMetadata(SIZE_BASED, reviewed="24081a27b4fb406c829a"),
    ("tapir", "ExportIssuesToBCF"): CommandMetadata(SIZE_BASED, reviewed="fc6cfe4a1054fcdfa757"),
    ("tapir", "FilterElements"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reason="Returns a matching subset.", reviewed="668c232163a3a35d7e2b"
    ),
    ("tapir", "FindDimensionStandard"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="6e246370d4759add5fc8"),
    ("tapir", "FindLibraryParts"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="5599a144ee3a622fc9a7"),
    ("tapir", "FindModelViewOption"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="aa22e146155d746f6735"),
    ("tapir", "FinishHierarchicalEditing"): CommandMetadata(SIZE_BASED, reviewed="98daf153739b43a60eca"),
    ("tapir", "FitInWindow"): CommandMetadata(SIZE_BASED, reviewed="818ef59149d0a568b194"),
    ("tapir", "Get2DBoundingBoxes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "boundingBoxes2D"),
        reviewed="726c08e45b5ab1140e82",
    ),
    ("tapir", "Get3DBoundingBoxes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "boundingBoxes3D"),
        reviewed="d22d68d08bfa3f446aca",
    ),
    ("tapir", "Get3DCutPlanes"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="741574ce15773eba5da3"),
    ("tapir", "Get3DCutawayStatus"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="8fa8b88ded671fffa582"),
    ("tapir", "Get3DDocumentSettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="8244aa4a50a4c6f9305d"),
    ("tapir", "Get3DFilterAndCutSettings"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="7bfb517299ae9e7cbd20"
    ),
    ("tapir", "Get3DGeometryOfElements"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elements", "geometries3D"), reviewed="0e34453e6759df6a5447"
    ),
    ("tapir", "Get3DModelBodiesOfElements"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elements", "elements"), reviewed="6bbd6a7d5c143dcecfed"
    ),
    ("tapir", "Get3DModelCounts"): CommandMetadata(
        SIZE_BASED, only_reads=True, outcome_lists=(OutcomeList("counts"),), reviewed="e1879be2606f7d9e8711"
    ),
    ("tapir", "Get3DProjectionSettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="4acea6ee7ee1b0a97319"),
    ("tapir", "Get3DStyleDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("names", "styles"),
        reviewed="601581cb42a536b8bf84",
    ),
    ("tapir", "Get3DStyles"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="7a855817eb68f41d2f20"),
    ("tapir", "Get3DWindowSettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="8abb5c2b86b15e1af7f7"),
    ("tapir", "GetActiveGraphicalOverrideCombination"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="8404ae95987f05f1634d"
    ),
    ("tapir", "GetAddOnVersion"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="d185d4da744ecb4effed"),
    ("tapir", "GetAddOnViewpointChildren"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="f4743be3e7addc565491"
    ),
    ("tapir", "GetAddOnViewpointRoots"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="49343ca957ef161af6f3"
    ),
    ("tapir", "GetAddOnViewpoints"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("viewpointIds", "viewpoints"),
        reviewed="b75f1747774a4f232b6b",
    ),
    ("tapir", "GetAllAutoTextKeys"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="ea03087acfeec80b36f3"),
    ("tapir", "GetAllElements"): CommandMetadata(
        HANDLE_PREFERRED,
        only_reads=True,
        outcome_lists=(OutcomeList("executionResultForDatabases", "database"),),
        reason="The input lists limit the search; elements are what it found.",
        reviewed="57aee3abcad69cc22d36",
    ),
    ("tapir", "GetAllElementsOfGroups"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("groups", "elementsOfGroups"),
        reviewed="94fdb02043ac9faa4989",
    ),
    ("tapir", "GetAllFavorites"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="f9a68a131866da9a4d98"),
    ("tapir", "GetAllProperties"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        reason="The input lists filter the project's properties.",
        reviewed="8eb44d5fab6e35a94acb",
    ),
    ("tapir", "GetAnalyticalLinks"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "links"),
        reviewed="15efb5146a58d709a54b",
    ),
    ("tapir", "GetAnalyticalLoadCases"): CommandMetadata(
        SIZE_BASED, only_reads=True, outcome_lists=(OutcomeList("loadCases"),), reviewed="4fd0f151c9f34ea6cba7"
    ),
    ("tapir", "GetAnalyticalLoadCombinations"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("loadCombinationIds", "loadCombinations"),
        reviewed="83a28793e5338ee7a24c",
    ),
    ("tapir", "GetAnalyticalLoadGroups"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("loadGroupIds", "loadGroups"),
        reviewed="073bbafbec6c539a6223",
    ),
    ("tapir", "GetAnalyticalLoads"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elements", "loads"), reviewed="84d826e3982be24515b6"
    ),
    ("tapir", "GetAnalyticalMemberDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "analyticalMembers"),
        reviewed="2949e52260876c948b70",
    ),
    ("tapir", "GetAnalyticalMemberPartGeometries"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("memberPartRefs", "geometries"),
        reviewed="66b0a59921846919cef9",
    ),
    ("tapir", "GetAnalyticalMemberTypesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "memberTypesOfElements"),
        reviewed="038f6890b3de54752881",
    ),
    ("tapir", "GetAnalyticalMembers"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="ee9b44f9758946db5e38"
    ),
    ("tapir", "GetAnalyticalModel"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="43daf0b77532fcdae9f7"),
    ("tapir", "GetAnalyticalModelCheckTypeId"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="0d0393ec2924036ce3f5"
    ),
    ("tapir", "GetAnalyticalModelVariation"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="f2f4829385816560f424"
    ),
    ("tapir", "GetAnalyticalReleases"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "releases"),
        reviewed="a015f4a134981dfd44e9",
    ),
    ("tapir", "GetAnalyticalSupports"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "supports"),
        reviewed="c24e2b8909458a69844e",
    ),
    ("tapir", "GetAnalyticalVisibilitySettings"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="0b6fb420903267baa579"
    ),
    ("tapir", "GetArcFromUser"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="036bdb10cd47534a3801"),
    ("tapir", "GetArchicadLicenseInfo"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="0710b6f007965eabbd6a"),
    ("tapir", "GetArchicadLocation"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="08281faa68b278ae36ce"),
    ("tapir", "GetArchicadReleaseInfo"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="74e215c4234dc12839c6"),
    ("tapir", "GetArchicadVisibility"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="4a2ffdd85ae771d8236a"),
    ("tapir", "GetAttributeIndexes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeTypes", "attributeIndexes"),
        reviewed="ca7b4d152809f1f2f6d5",
    ),
    ("tapir", "GetAttributesByType"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="f590fd34abdc611bd729"),
    ("tapir", "GetAttributesFromProject"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeTypes", "attributesByType"),
        reviewed="83782fb1aca058384afb",
    ),
    ("tapir", "GetAutoGroupMode"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="1a32d2ceeb2ef3e75230"),
    ("tapir", "GetAutoIntersect"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="68dc1c029a7f8f20cc40"),
    ("tapir", "GetAutoTextKeys"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="6c7e240fee822d9f36f2"),
    ("tapir", "GetAutoTextName"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("keys", "autoTextNames"),
        reviewed="a65d5af922a197096e43",
    ),
    ("tapir", "GetAvailableLibraryParts"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="0d390721fca4c761707e"
    ),
    ("tapir", "GetBodyMaterialsOfElements"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elements", "bodyMaterials"), reviewed="64cb6f76fae496c4feac"
    ),
    ("tapir", "GetBuildingMaterialPhysicalProperties"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "properties"),
        reviewed="c1978dd59d0f41545181",
    ),
    ("tapir", "GetBuildingMaterials"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "buildingMaterials"),
        reviewed="78a5f92a066b5e9347f4",
    ),
    ("tapir", "GetCalculatedParametersOfCurtainWallSubElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "calculatedParametersOfElements"),
        reviewed="c1e402e08af148fac06b",
    ),
    ("tapir", "GetCalculationUnits"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="479949bf332e7c54e0b8"),
    ("tapir", "GetCameras"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("cameraSets", "cameraSets"),
        reason="Answers the requested sets in order; an invalid set fails the whole call. Omitted sets list the project.",
        reviewed="d12df675e9580c23aa6a",
    ),
    ("tapir", "GetCategoryValuesOfDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementTypes", "categoryValuesOfDefaults"),
        reviewed="3d83a9ee7afa0c59d49e",
    ),
    ("tapir", "GetCategoryValuesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "categoryValuesOfElements"),
        reviewed="f204acd81d12bae76013",
    ),
    ("tapir", "GetClassificationItemParents"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("classificationItemIds", "classificationItemParents"),
        reviewed="4d95a6b0575b93319290",
    ),
    ("tapir", "GetClassificationItemVisibility"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("targets", "classificationItemVisibilities"),
        reviewed="8cedd6def12f46407de4",
    ),
    ("tapir", "GetClassificationsOfAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "attributeClassifications"),
        reviewed="10110f098ef78432f70d",
    ),
    ("tapir", "GetClassificationsOfElementDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementTypes", "elementDefaultClassifications"),
        reviewed="0f1aeb50a89a2548af49",
    ),
    ("tapir", "GetClassificationsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementClassifications"),
        reason="Classification systems form an independent column axis.",
        reviewed="bbd50d85f374ddb5476b",
    ),
    ("tapir", "GetClassificationsOfToolDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementTypes", "classificationsOfToolDefaults"),
        reviewed="73d6ca6c27048b9e9420",
    ),
    ("tapir", "GetCollisions"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        reason="Returns the colliding pairs of two element groups.",
        reviewed="3d1390531da8b438a559",
    ),
    ("tapir", "GetCommentsFromIssue"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="3ff670c4960635a32b2d"),
    ("tapir", "GetConnectedElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "connectedElements"),
        reviewed="113a88b7a96d6a6fa072",
    ),
    ("tapir", "GetContainingDatabases"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "databases"),
        reviewed="c809c4aeb76d0db60268",
    ),
    ("tapir", "GetCoordinateOrigins"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="1b16e3dc717d59530978"),
    ("tapir", "GetCurrentAnalyticalModel"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="a528cbe074e1c0e2cb20"
    ),
    ("tapir", "GetCurrentLayerCombination"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="d84b80d8bb343be85df2"
    ),
    ("tapir", "GetCurrentPenTable"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="99a69ef09af564d48212"),
    ("tapir", "GetCurrentRevisionChangesOfLayouts"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("layoutDatabaseIds", "currentRevisionChangesOfLayouts"),
        reviewed="903b435542a2a1e17b73",
    ),
    ("tapir", "GetCurrentTool"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="493cd857ff93daa81a10"),
    ("tapir", "GetCurrentViewImage"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="2719868fa5ea8d0383a0"),
    ("tapir", "GetCurrentWindowDrawingScale"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="f3b57a1e2c4d002e3415"
    ),
    ("tapir", "GetCurrentWindowType"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="bc35b5f49561ddb8ba85"),
    ("tapir", "GetCurtainWallAbsoluteBottoms"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "absoluteBottoms"),
        reviewed="eacc0a4544292bf0dfe7",
    ),
    ("tapir", "GetCustomCurveMemberStretch"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "stretches"),
        reviewed="826292034b175e316cdd",
    ),
    ("tapir", "GetCutPolygonsOfElements"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elements", "cutPolygons"), reviewed="12ce14665c625d3d2ff7"
    ),
    ("tapir", "GetDatabaseIdFromNavigatorItemId"): CommandMetadata(
        HANDLE_PREFERRED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "databases"),
        reviewed="797e4f6f755cf24344ba",
    ),
    ("tapir", "GetDatabases"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        reason="types filters the project's databases.",
        reviewed="6edf2bf0e9cffbbbfd73",
    ),
    ("tapir", "GetDefaultDesignOption"): CommandMetadata(
        SIZE_BASED,
        reason="Not a read: it creates a temporary slab and deletes it.",
        reviewed="01c110387db1c701cdda",
    ),
    ("tapir", "GetDescriptorsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "descriptorsOfElements"),
        reviewed="380c324daeaf13404916",
    ),
    ("tapir", "GetDesignOptionCombinationOfViews"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "designOptionCombinationOfViews"),
        reviewed="9ed1968ffa905358545f",
    ),
    ("tapir", "GetDesignOptionCombinations"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="65dc22ff5a0c907e6388"
    ),
    ("tapir", "GetDesignOptionForElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "designOptionForElements"),
        reviewed="4baf40b10283226e540a",
    ),
    ("tapir", "GetDesignOptionSets"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="d7140c3f4421f9536522"),
    ("tapir", "GetDesignOptions"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="ffe3dde0dc22dd4200b9"),
    ("tapir", "GetDetailsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional(
            "elements",
            "detailsOfElements",
            partial_output_types=("DetailsOfElement",),
        ),
        reason="The pinned client documents ordered errors with supplied elements; omitted elements search the project.",
        reviewed="18b8b7c71da480b3202e",
    ),
    ("tapir", "GetDialogAutoClose"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="b0f619c64a805104e6e1"),
    ("tapir", "GetDimensionData"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "dimensionsData"),
        reviewed="71e19b4969804cf641cc",
    ),
    ("tapir", "GetDimensionStandards"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="1b1cff71f54a46cec452"),
    ("tapir", "GetDocumentFrom3DDefaults"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="5a860b7fd15caf498a89"
    ),
    ("tapir", "GetDocumentRevisions"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="52f1a44e3ebfad0a96d1"),
    ("tapir", "GetDrawingContentBoxes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "contentBoxes"),
        reviewed="2cc5a8c921592c89c3ad",
    ),
    ("tapir", "GetDrawingNumberingGridLines"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="cb0931a40aecc6d5c1de"
    ),
    ("tapir", "GetDrawingPrimitivesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "drawingPrimitivesOfElements"),
        reviewed="08e80b8c4f076a82f2b8",
    ),
    ("tapir", "GetEditModeState"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="83a4836a1c6f677d458c"),
    ("tapir", "GetElectricalCircuits"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        outcome_lists=(OutcomeList("electricalCircuits"),),
        reason="The given circuits first, then every circuit of the given panels.",
        reviewed="208e73fa95cd5326fdc9",
    ),
    ("tapir", "GetElectricalDevices"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "electricalDevices"),
        reviewed="8ff5f580e1d66adc9e65",
    ),
    ("tapir", "GetElectricalPanels"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "electricalPanels"),
        reviewed="7145877c6103d5300800",
    ),
    ("tapir", "GetElectricalProjectSettings"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="d645dc1bae598a886378"
    ),
    ("tapir", "GetElementAtCoordinate"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="043b514bcfcc3f0a28a6"),
    ("tapir", "GetElementCategories"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="940a4952aa649690635b"),
    ("tapir", "GetElementChangesSince"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="f39163acfc1924a98cb1"
    ),
    ("tapir", "GetElementConnections"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "executionResults"),
        reason="Execution results align to elements; connections are an independent set of element pairs.",
        reviewed="1331f899e945b1c8e579",
    ),
    ("tapir", "GetElementFieldDefinitions"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="6fcb9505fca70db4d0d2"
    ),
    ("tapir", "GetElementFields"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elements", "elementFields"), reviewed="a529309ad04696af8c37"
    ),
    ("tapir", "GetElementFromUser"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="646690e3b20456f55b11"),
    ("tapir", "GetElementPreviewImage"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="88a079f65264ee90e7f8"),
    ("tapir", "GetElementSetData"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementSets", "elementSets"),
        reviewed="efe5984eba79158e885a",
    ),
    ("tapir", "GetElementSetsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementSetsOfElements"),
        reviewed="7b7d90af7b0861a5838c",
    ),
    ("tapir", "GetElementTable"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        outcome_lists=(OutcomeList("executionResultForDatabases", unit="database"),),
        reason="Rows follow elements if given, but criteria leave some out, and offset and nextOffset page upstream.",
        reviewed="9ea6417253ec9d5d30fb",
    ),
    ("tapir", "GetElementTrims"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementTrims"),
        reviewed="3cccb5d24145a0cebe4d",
    ),
    ("tapir", "GetElementTypeNames"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elementTypes", "names"), reviewed="8b631cd66b464e64fb80"
    ),
    ("tapir", "GetElementUserData"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementUserData"),
        reviewed="067694d815d3647a34ce",
    ),
    ("tapir", "GetElementsAttachedToIssue"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="063948abea90db196c42"
    ),
    ("tapir", "GetElementsByCriteria"): CommandMetadata(
        HANDLE_PREFERRED,
        only_reads=True,
        outcome_lists=(OutcomeList("executionResultForDatabases", unit="database"),),
        reason="The input lists are filters; elements are what the search found.",
        reviewed="eac40845e5f2d3bdbdf1",
    ),
    ("tapir", "GetElementsByIFCIds"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("ifcIds", "elementsByIFCIds"),
        reviewed="c4b5646faebad59997f8",
    ),
    ("tapir", "GetElementsInCreationOrder"): CommandMetadata(
        HANDLE_PREFERRED,
        only_reads=True,
        outcome_lists=(OutcomeList("executionResultForDatabases", unit="database"),),
        reason="Archicad determines the returned order.",
        reviewed="dc77baa27f728abeb841",
    ),
    ("tapir", "GetElementsInDrawOrder"): CommandMetadata(
        HANDLE_PREFERRED,
        only_reads=True,
        outcome_lists=(OutcomeList("executionResultForDatabases", unit="database"),),
        reason="Archicad determines the returned order.",
        reviewed="15f847535e74589b43eb",
    ),
    ("tapir", "GetElementsOfDesignOptions"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("designOptions", "elementsOfDesignOptions"),
        reviewed="c4f1004c219c80722240",
    ),
    ("tapir", "GetElementsOfGroups"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("groups", "elementsOfGroups"),
        reviewed="3577d7d9fe5bff0cdc41",
    ),
    ("tapir", "GetExportTolerance"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="bc83884034244106fc86"),
    ("tapir", "GetFavoriteContents"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        outcome_lists=(OutcomeList("favorites"),),
        reason="folderPath is one path; the results are the contents of that folder.",
        reviewed="85eb8bf27160edbf6206",
    ),
    ("tapir", "GetFavoriteDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("favorites", "favoriteDefaults"),
        reviewed="39129e807319a3965b99",
    ),
    ("tapir", "GetFavoriteDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("favorites", "favoriteDetails"),
        reviewed="70db0eee080ef1d9e12b",
    ),
    ("tapir", "GetFavoriteFolders"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="3b2b95d974f0cda19c05"),
    ("tapir", "GetFavoritePreviewImage"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="ef082fd2603a820f4d8b"),
    ("tapir", "GetFavoriteSettings"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("favorites", "favoriteSettings"),
        reviewed="6ac248cc694b867104e3",
    ),
    ("tapir", "GetFavoritesByType"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="c7da8d8d59151cd0bc15"),
    ("tapir", "GetFieldsOfElementDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementTypes", "fieldsOfElementDefaults"),
        reviewed="184172abf4d3b1e786a4",
    ),
    ("tapir", "GetFills"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "fills"),
        reviewed="fde63788b4483db30c2e",
    ),
    ("tapir", "GetFontsByName"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("fontNames", "fonts"),
        reviewed="84be7c592c135cc0ad34",
    ),
    ("tapir", "GetGDLDate"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="85b782c108c3dc4dc364"),
    ("tapir", "GetGDLParametersOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "gdlParametersOfElements"),
        reviewed="87b2b232100a0bcab245",
    ),
    ("tapir", "GetGDLParametersOfLibraryParts"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "gdlParametersOfLibraryParts"),
        reviewed="cdbd42e9e4a562c8c8f6",
    ),
    ("tapir", "GetGDLUserGlobals"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="94f69602b14045aa244d"),
    ("tapir", "GetGeoLocation"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="54aee274211b4effd14c"),
    ("tapir", "GetGhostStorySettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="cd61e6536b19dc627536"),
    ("tapir", "GetGraphicOverrideCombinations"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="a3ca8b8aa03f6cc798c5"
    ),
    ("tapir", "GetGraphicOverrideRuleGroups"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="726780f6766483975b50"
    ),
    ("tapir", "GetGraphicOverrideRules"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="913766797645ddf0c2c5"),
    ("tapir", "GetGraphicOverrideRulesByName"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("graphicOverrideRules", "graphicOverrideRules"),
        reviewed="387ca46d4271b2e9cd20",
    ),
    ("tapir", "GetGraphicalOverrideStyleOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "styles"),
        reviewed="726fff3c75e08833f824",
    ),
    ("tapir", "GetGridElementDefaults"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="7070051190f64fca0a1f"),
    ("tapir", "GetGridElements"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="a3c501fddeff57a599ae"),
    ("tapir", "GetGridSettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="3b5284dec94ab832437a"),
    ("tapir", "GetGroupsOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        only_reads=True,
        positional=Positional("elements", "groupGuids"),
        reviewed="f7c93351a92c1fdb308f",
    ),
    ("tapir", "GetHierarchicalElementOwners"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "owners"),
        reviewed="8b2ad72aab3224147eaf",
    ),
    ("tapir", "GetHotlinkDesignOptionTableDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("hotlinkNodes", "hotlinkDesignOptionTables"),
        reviewed="5226baf2536ed7ca965d",
    ),
    ("tapir", "GetHotlinkDesignOptionTables"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("hotlinks", "hotlinkDesignOptionTables"),
        reviewed="089869e6ef275b19af55",
    ),
    ("tapir", "GetHotlinkOwnersOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "hotlinkOwners"),
        reviewed="be9dfc5a241e697ffc45",
    ),
    ("tapir", "GetHotlinkProxyElementTable"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("hotlinkInstances", "proxyElementTables"),
        reviewed="0cc14f8ecc0c17b108ad",
    ),
    ("tapir", "GetHotlinkSourceStatus"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("hotlinks", "hotlinkSourceStatuses"),
        reviewed="02a231a9a62dc88e9847",
    ),
    ("tapir", "GetHotlinks"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="90bea1b6671d81fcc12b"),
    ("tapir", "GetHotspotsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "hotspotsOfElements"),
        reviewed="8d7a70ff1baeb2a525cc",
    ),
    ("tapir", "GetIFCAssignments"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="4fdccb52a00357eda707"),
    ("tapir", "GetIFCAttributesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementIFCAttributes"),
        reviewed="49cd5584292b25d16dda",
    ),
    ("tapir", "GetIFCClassificationReferencesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementIFCClassificationReferences"),
        reviewed="413c89bf9c799f19f622",
    ),
    ("tapir", "GetIFCExportTranslators"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="756fd3f76a2ec463a44a"),
    ("tapir", "GetIFCIdsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementIFCIds"),
        reviewed="4b3403c5d0a4e55fc5ec",
    ),
    ("tapir", "GetIFCPropertiesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementIFCProperties"),
        reviewed="f6db0c4cadb6bcd9f16d",
    ),
    ("tapir", "GetIFCSpatialStructure"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elements"),
        reviewed="98b27a621131d79c0f3e",
    ),
    ("tapir", "GetIFCTypeOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementIFCTypes"),
        reviewed="783f3195d49143d91b14",
    ),
    ("tapir", "GetIssues"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="5ebe35957344bbc91300"),
    ("tapir", "GetKeynoteAutoTexts"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("keynoteItems", "autoTexts"),
        reviewed="ea3f2998131d86ef39ce",
    ),
    ("tapir", "GetKeynoteTree"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="bae048623730768ae542"),
    ("tapir", "GetLCSOfAnalyticalMembers"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("memberParts", "localCoordinateSystems"),
        reviewed="9cb20e9a544c6a0c216d",
    ),
    ("tapir", "GetLast3DDefaultLevels"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementTypes", "levels"),
        reviewed="fdc1994a6638c38fd088",
    ),
    ("tapir", "GetLastValidEmbeddedLibraryPartName"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="d444e0d7b4f055af944e"
    ),
    ("tapir", "GetLayerCombinations"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributes", "layerCombinations"),
        reviewed="d5792c096350af0e8081",
    ),
    ("tapir", "GetLayerOfElementDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementTypes", "layersOfElementDefaults"),
        reviewed="8d4f11cc731b92182260",
    ),
    ("tapir", "GetLayoutCustomScheme"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="00880705fd9096d069ba"),
    ("tapir", "GetLayoutSettings"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("layoutDatabaseIds", "layoutSettings"),
        reviewed="35fafa204ad5882603fe",
    ),
    ("tapir", "GetLayoutSubsetSettings"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "subsetSettings"),
        reviewed="043b5e1528a35d6f04eb",
    ),
    ("tapir", "GetLibPartTransformations"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "transformations"),
        reviewed="f76a5af89fbbd5cc7df3",
    ),
    ("tapir", "GetLibraries"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="a52aa2969a647ed8a3fe"),
    ("tapir", "GetLibrariesOfLibParts"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "libraries"),
        reviewed="a187705328d2f666113e",
    ),
    ("tapir", "GetLibraryPart2DPrimitives"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="41cae8ff1039881754a6"
    ),
    ("tapir", "GetLibraryPartCustomSection"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="d338899fb7b70f3ce8e1"
    ),
    ("tapir", "GetLibraryPartDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "libraryParts"),
        reviewed="998ccba9286484719c8e",
    ),
    ("tapir", "GetLibraryPartFileInfo"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("files", "files"),
        reviewed="f3c27a015fc2b25283fb",
    ),
    ("tapir", "GetLibraryPartIdentities"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "identities"),
        reviewed="bce12ac068f602cdb790",
    ),
    ("tapir", "GetLibraryPartMetadata"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "libraryParts"),
        reviewed="02311138116adfc2644b",
    ),
    ("tapir", "GetLibraryPartOriginalLocations"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "locations"),
        reviewed="30d66ff4365c49141e31",
    ),
    ("tapir", "GetLibraryPartParameterValues"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "libraryParts"),
        reviewed="7878f38a4dc932074db3",
    ),
    ("tapir", "GetLibraryPartPictures"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="263d8ff9f7bdd352e54e"),
    ("tapir", "GetLibraryPartScripts"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "libraryParts"),
        reviewed="66a85bdfe142bbbdd73d",
    ),
    ("tapir", "GetLibraryPartSection"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="2022e2915a808b791a40"),
    ("tapir", "GetLibraryPartSections"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "libraryParts"),
        reviewed="1721e29c14bba8fe8905",
    ),
    ("tapir", "GetLibraryPartTypeDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "libraryParts"),
        reviewed="2375b5049434a31cee97",
    ),
    ("tapir", "GetLineFromUser"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="40d4f1f45b1f0edec8d3"),
    ("tapir", "GetLinkedPropertyObjectsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "linkedPropertyObjectsOfElements"),
        reviewed="77111c04b54e296f7bcf",
    ),
    ("tapir", "GetLinksOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "linksOfElements"),
        reviewed="8a94bfa2a04070e27c8d",
    ),
    ("tapir", "GetLockableObjectSetStatus"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="b6fc64a17f4476ad57e1"
    ),
    ("tapir", "GetMEPDistributionSystems"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="a75adaa0fe0966d2165b"
    ),
    ("tapir", "GetMEPElementDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementDetails"),
        reviewed="0dfbce4b06d7c4734669",
    ),
    ("tapir", "GetMEPElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        reason="The input lists filter the project's MEP elements.",
        reviewed="d175e417d41547a4159d",
    ),
    ("tapir", "GetMEPPhysicalSystemsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "physicalSystemsOfElements"),
        reviewed="129cde5faf829c71e649",
    ),
    ("tapir", "GetMEPPorts"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementPorts"),
        reviewed="572f872b62e097692613",
    ),
    ("tapir", "GetMEPPreferenceTableContainers"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("domains", "containers"),
        reviewed="34124588d813eee5d5ff",
    ),
    ("tapir", "GetMEPPreferenceTableRows"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("keys", "rows"),
        reviewed="cec6872897339280359a",
    ),
    ("tapir", "GetMEPPreferenceTables"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="e13720c7d37d54fed109"),
    ("tapir", "GetMEPRoutingElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "routingElements"),
        reviewed="ecd508aab6c1738951ca",
    ),
    ("tapir", "GetMEPRoutingParameters"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "routingParameters"),
        reviewed="b9ae4133a89320df9ef7",
    ),
    ("tapir", "GetMEPSystemGroups"): CommandMetadata(
        SIZE_BASED, only_reads=True, outcome_lists=(OutcomeList("systemGroups"),), reviewed="a68ae221b9b9535564e1"
    ),
    ("tapir", "GetMEPSystems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "mepSystems"),
        reviewed="3574d08256e0f06495e7",
    ),
    ("tapir", "GetMEPToolDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("domains", "toolDefaults"),
        reviewed="0c8dc95c095b7edd59db",
    ),
    ("tapir", "GetMagicWandSettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="f35540cfeacdd06b1bfa"),
    ("tapir", "GetMainGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        only_reads=True,
        positional=Positional("groups", "mainGroups"),
        reviewed="b3f96c796fb4c012f583",
    ),
    ("tapir", "GetMarkerParametersOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "markerParametersOfElements"),
        reviewed="71f1ab3122230933beab",
    ),
    ("tapir", "GetMarquee"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="cfb9175ca4a0c9bd6577"),
    ("tapir", "GetMergedElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "elementMerges"),
        reviewed="186b9356e3f4bc9694cd",
    ),
    ("tapir", "GetMissingAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        reason="The input lists limit a search of the project.",
        reviewed="357f88413473d385e310",
    ),
    ("tapir", "GetMissingLibPartNames"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "libPartNames"),
        reviewed="dcd0b62dc932f3c9f47d",
    ),
    ("tapir", "GetModelExtent"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="cfbe852072386d44c8f1"),
    ("tapir", "GetModelSummary"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        outcome_lists=(
            OutcomeList("byProperty", unit="property"),
            OutcomeList("executionResultForDatabases", unit="database"),
        ),
        reason="byProperty follows groupByProperties, but only adds to the counts, which must not depend on that list.",
        reviewed="434a5773f946715cc318",
    ),
    ("tapir", "GetModelViewOptionDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("modelViewOptions", "modelViewOptionDetails"),
        reviewed="f9e56d0eb07cf9414ef8",
    ),
    ("tapir", "GetModelViewOptions"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="d4058dc752e400508b4b"),
    ("tapir", "GetModulData"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("names", "modulData"),
        reviewed="ecd544b1e07287f76981",
    ),
    ("tapir", "GetNavigatorItemTree"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="640e7183a1fe36a92562"),
    ("tapir", "GetNavigatorParentItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "parentItems"),
        reviewed="a38b83f541a7535fe6dd",
    ),
    ("tapir", "GetNoteAutoTextKeywords"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("autoTextIds", "keywords"),
        reviewed="052bba9dc19ecc9911b2",
    ),
    ("tapir", "GetNoteAutotexts"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="4a3264cada11fc6cd1ca"),
    ("tapir", "GetOpeningDefault"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="6a586d3d703c8f0f68a8"),
    ("tapir", "GetOpeningDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "openings"),
        reviewed="d1975eff42aaef4560d8",
    ),
    ("tapir", "GetOpeningFloorPlanParameters"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "openings"),
        reviewed="64a164be2e705c67e0e2",
    ),
    ("tapir", "GetOpeningSymbolParameters"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "openings"),
        reviewed="345ddace903e43654715",
    ),
    ("tapir", "GetOpeningTransformations"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "openingTransformations"),
        reviewed="f4bd4b75ec9b2d2e0d3a",
    ),
    ("tapir", "GetPens"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("indices", "pens"),
        reviewed="b4d23eaba6ab7014c860",
    ),
    ("tapir", "GetPointFromUser"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="30b3945baa977841f018"),
    ("tapir", "GetPolygonFromUser"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="117591a025cd5354026f"),
    ("tapir", "GetPolygonVertexIdsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "polygonVertexIdsOfElements"),
        reviewed="da7d6cafa5ec2ed46b24",
    ),
    ("tapir", "GetPrinterAndPlotterInfo"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="b2bd83969357fce5dfa6"
    ),
    ("tapir", "GetPrinterInfo"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="2e720cc44e74c680e399"),
    ("tapir", "GetProductVersionInfo"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="5f00c9841a2685f0100a"),
    ("tapir", "GetProfileValuesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "profileValuesOfElements"),
        reviewed="77cf18214e71ea12278d",
    ),
    ("tapir", "GetProfiles"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "profiles"),
        reviewed="5dddc0b00249f5401592",
    ),
    ("tapir", "GetProjectData"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("names", "values"),
        reviewed="24850143c1ea9a6c3d80",
    ),
    ("tapir", "GetProjectDataKeys"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="0cfebc4207744e28d794"),
    ("tapir", "GetProjectInfo"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="270ec68c46324cf021ec"),
    ("tapir", "GetProjectInfoFields"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="32578f83b0dcab43da96"),
    ("tapir", "GetProjectInfoGroups"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="418872c38df0c434ab52"),
    ("tapir", "GetProjectNotes"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="b94e75f639b3f9626083"),
    ("tapir", "GetProjectPreferences"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="beb00942748b25148230"),
    ("tapir", "GetPropertiesOfToolDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementTypes", "propertiesOfToolDefaults"),
        reviewed="60f894693b2473383ce4",
    ),
    ("tapir", "GetPropertyAvailabilityOfDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("properties", "propertyAvailabilities"),
        reviewed="e8e8f026cf1251d0b951",
    ),
    ("tapir", "GetPropertyDefinitionsOfAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "propertyDefinitionsOfAttributes"),
        reviewed="a55dd1b357977b67e091",
    ),
    ("tapir", "GetPropertyDefinitionsOfElementComponents"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementComponents", "propertyDefinitionsOfElementComponents"),
        reviewed="bfd5954f1d28ffbadf0b",
    ),
    ("tapir", "GetPropertyEditability"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "editabilityOfElements"),
        outcome_lists=(
            OutcomeList("editabilityOfElementTypeDefaults"),
            OutcomeList("editabilityOfPropertyDefinitionDefaults"),
        ),
        reason="The other two lists follow elementTypes and properties.",
        reviewed="3e1a21408f32f636cb6a",
    ),
    ("tapir", "GetPropertyExpressionReferences"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("propertyIds", "references"),
        reviewed="8d3ca96f8771a7510e17",
    ),
    ("tapir", "GetPropertyObjectsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "propertyObjectsOfElements"),
        reviewed="76affe52708971e9a4d3",
    ),
    ("tapir", "GetPropertyValueSummary"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("properties", "propertyValueSummaries"),
        outcome_lists=(OutcomeList("executionResultForDatabases", unit="database"),),
        reviewed="f13f984beece162403e6",
    ),
    ("tapir", "GetPropertyValuesOfAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "propertyValuesForAttributes"),
        reviewed="64f1bec278b6d519a772",
    ),
    ("tapir", "GetPropertyValuesOfElementComponents"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elementComponents", "propertyValuesForElementComponents"),
        reason="Components form the returned row axis. Properties form an independent column axis.",
        reviewed="b9fb642d246e3cbe48ad",
    ),
    ("tapir", "GetPropertyValuesOfElementDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("properties", "propertyValues"),
        reviewed="6cdb7093e7fbf600cfb4",
    ),
    ("tapir", "GetPropertyValuesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "propertyValuesForElements"),
        reason="Only the element rows align. Properties form an independent column axis.",
        reviewed="c23a2305a0ce7739a7fb",
    ),
    ("tapir", "GetPublisherSets"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="0ab526852cb716740ae6"),
    ("tapir", "GetQuantitiesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "quantitiesOfElements"),
        reviewed="18e107760ddeb5144567",
    ),
    ("tapir", "GetRailingSegmentPatterns"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elements", "railings"), reviewed="be18ca232eb5913741d6"
    ),
    ("tapir", "GetRelationsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "relations"),
        reviewed="01dd6f7e4630351146e5",
    ),
    ("tapir", "GetRenderingScenes"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="7cb7678e20b7b2b2010e"),
    ("tapir", "GetRenovationFilters"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="d4c619717005e65f5950"),
    ("tapir", "GetRenovationStatusNames"): CommandMetadata(
        SIZE_BASED, only_reads=True, outcome_lists=(OutcomeList("renovationStatuses"),), reviewed="89981e04ff0d62b84cc4"
    ),
    ("tapir", "GetRenovationStatusOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "renovationStatuses"),
        reviewed="4e12e169bfda5510ecf5",
    ),
    ("tapir", "GetReservationStatusOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "reservationStatuses"),
        reviewed="9e2dd359b28ffc285bbf",
    ),
    ("tapir", "GetRevisionChangeCustomScheme"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="7a32ae8c21018100f04c"
    ),
    ("tapir", "GetRevisionChanges"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="301caaa9bab222b6ed49"),
    ("tapir", "GetRevisionChangesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "revisionChangesOfElements"),
        reviewed="f0121f10fea7d99b50eb",
    ),
    ("tapir", "GetRevisionIssues"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="8dc02cd326a3c228da8e"),
    ("tapir", "GetRoofPlanes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "roofPlanesOfElements"),
        reviewed="d35354d4c1d94d5bdc86",
    ),
    ("tapir", "GetRoomImage"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="133bb69eef6aae73fb92"),
    ("tapir", "GetSchedules"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="d914dc1632f02c6c889f"),
    ("tapir", "GetSectionElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        outcome_lists=(OutcomeList("executionResultForDatabases", "database"),),
        reason="The input lists limit the search; elements are what it found.",
        reviewed="e21eaadc2bb1bc4b488f",
    ),
    ("tapir", "GetSectionsAndElevationsDetails"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "detailsOfElements"),
        reviewed="0793d2a389f86b389ee5",
    ),
    ("tapir", "GetSelectedElements"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="095560c98683b1f26d0d"
    ),
    ("tapir", "GetShapePrimitivesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "shapePrimitivesOfElements"),
        reviewed="fccf9bfbae9649b45146",
    ),
    ("tapir", "GetSkylightHolePolygons"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "skylightHolePolygons"),
        reviewed="18022c5ee284b606a6fb",
    ),
    ("tapir", "GetSnapPointsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "snapPointsOfElements"),
        reviewed="4ce1c41c3e8f8e270432",
    ),
    ("tapir", "GetSolidElementLinks"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "solidLinks"),
        reviewed="a96757cf0c0cbb074faa",
    ),
    ("tapir", "GetSpecialFolders"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("folderTypes", "folderPaths"),
        reviewed="84840290f0da2416af0a",
    ),
    ("tapir", "GetSplineMaxDistances"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("splines", "results"), reviewed="ab0d5ae3afee64c62bab"
    ),
    ("tapir", "GetStairSymbolParametersOfDefaults"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        reason="Parameter names filter the symbols and do not determine their order.",
        reviewed="9cc030b8f48dc0f881f6",
    ),
    ("tapir", "GetStories"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="6e24a4b6c271edea1d06"),
    ("tapir", "GetStoryControlPrimitives"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="c67e10c0c294665d701c"
    ),
    ("tapir", "GetStructureDisplay"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="054ddff08650c3d48339"),
    ("tapir", "GetSubelementsOfHierarchicalElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "subelements"),
        reviewed="5a70dd84b7eee5e651bc",
    ),
    ("tapir", "GetSunSettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="9fe8825aedcb5a3cf673"),
    ("tapir", "GetSurfaceQuantitiesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "surfaceQuantitiesOfElements"),
        reason="Covering elements are shared context, not a parallel input list.",
        reviewed="b01e4d1f0da84fdcc8ff",
    ),
    ("tapir", "GetSurfaceTypesOfElements"): CommandMetadata(
        SIZE_BASED, only_reads=True, positional=Positional("elements", "surfaceTypes"), reviewed="a90b3672f65c72601a22"
    ),
    ("tapir", "GetSurfaces"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "surfaces"),
        reviewed="3f41555bfa5da089597d",
    ),
    ("tapir", "GetSurveyPointTransformation"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="ecc3d52e95ce8e4c4bd9"
    ),
    ("tapir", "GetSuspendGroupsMode"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="0a4c77f7095fc5ab1ed0"),
    ("tapir", "GetTeamworkAccessRights"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("accessRights", "accessRights"),
        reviewed="d89d319aaccd09191cff",
    ),
    ("tapir", "GetTeamworkOwnersOfDatabases"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("databases", "owners"),
        reviewed="03f3f5c190a26e0002d3",
    ),
    ("tapir", "GetTeamworkProjectInfo"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="04fdcc7ad170661aa670"),
    ("tapir", "GetTeamworkRightsOfObjects"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("objectIds", "rights"),
        reviewed="362e77409f5e097cf152",
    ),
    ("tapir", "GetTeamworkStatus"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="2d7c33551581dc5628d3"),
    ("tapir", "GetTextureCoordinates"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "textureCoordinates"),
        reviewed="b4fffa35eb02c5c7c850",
    ),
    ("tapir", "GetToolboxItems"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="dc2f9e166e9e35689e84"),
    ("tapir", "GetTypedPropertyValuesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "propertyValuesForElements"),
        reason="Only the element rows align. Properties form an independent column axis.",
        reviewed="b61ea64340c82380d0d7",
    ),
    ("tapir", "GetURLReferencesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "urlReferences"),
        reviewed="d52a25cc2c56388ad7b4",
    ),
    ("tapir", "GetUnusedAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        reason="types limits a search; the types come back in a fixed order.",
        reviewed="15ab2eeb4750dc5f2357",
    ),
    ("tapir", "GetUnusedLibraryParts"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="8910cd08f075edc6808d"),
    ("tapir", "GetUsedAttributes"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="f2b9c981370d140edfe9"),
    ("tapir", "GetUserDataOfAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "userDataOfAttributes"),
        reviewed="dad0c2549849141b2825",
    ),
    ("tapir", "GetUserDataOfGroups"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("groups", "userDataOfGroups"),
        reviewed="7d2e97f2355d7f48dde6",
    ),
    ("tapir", "GetUserGSID"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="0e4be42e18acbe0c2027"),
    ("tapir", "GetView2DTransformations"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "transformations"),
        reason="With databases instead of navigatorItemIds, the results follow the databases.",
        reviewed="46c5f98b6dca60e50abb",
    ),
    ("tapir", "GetViewOptions"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="0bf0036350f07559886c"),
    ("tapir", "GetViewSettings"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "viewSettings"),
        reviewed="7dd5f2c4af5d16a816dc",
    ),
    ("tapir", "GetVisibleSkinStatus"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "visibleSkinStatuses"),
        reviewed="87c75ced88dfa4787e44",
    ),
    ("tapir", "GetZoneBoundaries"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("zones", "zoneBoundariesOfZones"),
        reviewed="0b1f5eb44518b9d11965",
    ),
    ("tapir", "GetZoneLabelingSettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="379a93c75ff73fe4bf78"),
    ("tapir", "GetZoneReductions"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "reductionsOfZones"),
        reviewed="4aef7a94b3a51e93b13b",
    ),
    ("tapir", "GetZoneStampOfDefaults"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="963f94ff3a3c624cbb84"),
    ("tapir", "GrantElements"): CommandMetadata(SIZE_BASED, reviewed="af173a17824a8ecef41b"),
    ("tapir", "GrantProjectData"): CommandMetadata(SIZE_BASED, reviewed="1b8c536fd7385b4c6ad6"),
    ("tapir", "HighlightElements"): CommandMetadata(
        SIZE_BASED,
        paired_inputs=("elements", "highlightedColors"),
        reviewed="a0b0d4895da88775b7d3",
    ),
    ("tapir", "IFCFileOperation"): CommandMetadata(SIZE_BASED, reviewed="0ccfee84535763a2acea"),
    ("tapir", "ImportAttributesFromProject"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributeTypes", "attributesByType"),
        reviewed="15ce63c60a47043f7dc6",
    ),
    ("tapir", "ImportClassificationsXml"): CommandMetadata(HANDLE_PREFERRED, reviewed="be4a26be51d516413df9"),
    ("tapir", "ImportFavorites"): CommandMetadata(
        SIZE_BASED,
        reason="Returns the names that are new in the project, sorted.",
        reviewed="f84845bc9c0f827de932",
    ),
    ("tapir", "ImportIssuesFromBCF"): CommandMetadata(SIZE_BASED, reviewed="223970844c682f01fac5"),
    ("tapir", "ImportMarkupsFromPDF"): CommandMetadata(HANDLE_PREFERRED, reviewed="7f9239423acbc71254eb"),
    ("tapir", "ImportPropertiesXml"): CommandMetadata(HANDLE_PREFERRED, reviewed="c3de065be236d1821f13"),
    ("tapir", "InsertStory"): CommandMetadata(SIZE_BASED, reviewed="c3f5a424f02966c5cd04"),
    ("tapir", "InterpretAutoTexts"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("autoTexts", "values"),
        reviewed="c8dedfd3cd4786dc9382",
    ),
    ("tapir", "InterpretGDLScript3D"): CommandMetadata(SIZE_BASED, reviewed="598167f99c8452b35533"),
    ("tapir", "IsLibraryPartSubtypeOf"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("libraryParts", "results"),
        reviewed="7d3dd6eb0a7b630d7959",
    ),
    ("tapir", "IsUsableGDLString"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("strings", "results"),
        reviewed="24142b07d4c1e03ad359",
    ),
    ("tapir", "LinkElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("links", "executionResults"),
        reviewed="f9e13aed002c2989155d",
    ),
    ("tapir", "LockElements"): CommandMetadata(SIZE_BASED, reviewed="a2b527fd6e00978a9765"),
    ("tapir", "MakePropertyAvailableForElements"): CommandMetadata(SIZE_BASED, reviewed="48f253728cd97d27d6ef"),
    ("tapir", "MakePropertyUnavailableForElements"): CommandMetadata(SIZE_BASED, reviewed="2df2e95facab5eb9d05d"),
    ("tapir", "MeasureTexts"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("texts", "measurements"),
        reviewed="b0bf0939448118c5694b",
    ),
    ("tapir", "MergeElements"): CommandMetadata(SIZE_BASED, reviewed="3ade61442e1886792876"),
    ("tapir", "MergeFile"): CommandMetadata(
        HANDLE_PREFERRED,
        reason="Returns the IDs of every merged element.",
        reviewed="8848a1d396e59f417ca7",
    ),
    ("tapir", "MirrorElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithMirrorAxes", "executionResults"),
        reviewed="75dee39f95eb06453684",
    ),
    ("tapir", "ModelToScreen"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("coordinates", "screenPoints"),
        reviewed="7a118774905c6ac89cf6",
    ),
    ("tapir", "ModifyAngleDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("angleDimensionsWithDetails", "executionResults"),
        reviewed="089c8fef2d69fc6ff83b",
    ),
    ("tapir", "ModifyAssociativeDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("dimensionsWithDetails", "executionResults"),
        reviewed="ce643137cc3585ec4a56",
    ),
    ("tapir", "ModifyBeams"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("beamsWithDetails", "executionResults"),
        reviewed="bf96d301b86bcc1ea2cc",
    ),
    ("tapir", "ModifyCameraSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("cameraSets", "executionResults"),
        reviewed="49cec322391a7436c598",
    ),
    ("tapir", "ModifyCameras"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("cameras", "executionResults"),
        reviewed="436c118311e98b362c4d",
    ),
    ("tapir", "ModifyChangeMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("changeMarkersWithDetails", "executionResults"),
        reviewed="bfd871edffb377126a40",
    ),
    ("tapir", "ModifyColumns"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("columnsWithDetails", "executionResults"),
        reviewed="8617310fb9f9dd8192b4",
    ),
    ("tapir", "ModifyCurtainWallClasses"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("curtainWallsWithClasses", "executionResults"),
        reviewed="45824e5e4274d4f91819",
    ),
    ("tapir", "ModifyCurtainWallFrames"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("framesWithDetails", "executionResults"),
        reviewed="0e1a756e48100205ef07",
    ),
    ("tapir", "ModifyCurtainWallPanels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("panelsWithDetails", "executionResults"),
        reviewed="35868fdffc7fe56cfaaa",
    ),
    ("tapir", "ModifyCurtainWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("curtainWallsWithDetails", "executionResults"),
        reviewed="66ea575421aec62e206a",
    ),
    ("tapir", "ModifyDetailMarkers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("detailMarkersWithDetails", "executionResults"),
        reviewed="00ae2b983949fe3dfb01",
    ),
    ("tapir", "ModifyDoors"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("doorsWithDetails", "executionResults"),
        reviewed="0cb8636b37e80b2f9b2a",
    ),
    ("tapir", "ModifyElectricalCircuits"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalCircuitsData", "executionResults"),
        reviewed="eb1015a3f4fa42f74247",
    ),
    ("tapir", "ModifyElectricalDevices"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalDevicesData", "executionResults"),
        reviewed="775878b4d9e7390b71e7",
    ),
    ("tapir", "ModifyElectricalPanels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("electricalPanelsData", "executionResults"),
        reviewed="7c09ebbe52753c988764",
    ),
    ("tapir", "ModifyElectricalProjectSettings"): CommandMetadata(SIZE_BASED, reviewed="aec925b282b78a36752e"),
    ("tapir", "ModifyGraphicOverrideCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideCombinations", "executionResults"),
        reviewed="3a0185ca6cac48ac6a6b",
    ),
    ("tapir", "ModifyGraphicOverrideRules"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRules", "executionResults"),
        reviewed="b3f47d54602f1c4f88e9",
    ),
    ("tapir", "ModifyHatches"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hatchesWithDetails", "executionResults"),
        reviewed="2fe5f94d03b054c979ae",
    ),
    ("tapir", "ModifyKeynoteFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("foldersData", "executionResults"),
        reviewed="a707b4680a1d5e1f9294",
    ),
    ("tapir", "ModifyKeynoteItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("itemsData", "executionResults"),
        reviewed="f60a3f1376cf5d0e9e4d",
    ),
    ("tapir", "ModifyLabels"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("labelsWithDetails", "executionResults"),
        reviewed="d223eeb3f131ba9af444",
    ),
    ("tapir", "ModifyLamps"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("lampsWithDetails", "executionResults"),
        reviewed="93b64a8b7c36f0c97f68",
    ),
    ("tapir", "ModifyLayers"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layers", "executionResults"),
        reviewed="e0e5f777478e6c8bf0c6",
    ),
    ("tapir", "ModifyLevelDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("levelDimensionsWithDetails", "executionResults"),
        reviewed="3e6b46390f724836b861",
    ),
    ("tapir", "ModifyLibraryList"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(
            OutcomeList("addResults"),
            OutcomeList("removeResults"),
        ),
        reason="Separate additions and removals yield independent outcome lists.",
        reviewed="d4eebe58cc790a33daa4",
    ),
    ("tapir", "ModifyMEPElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="18d187c1b05b0815de80",
    ),
    ("tapir", "ModifyMEPPhysicalSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("physicalSystemsData", "executionResults"),
        reviewed="c9af5eefef4380b4e786",
    ),
    ("tapir", "ModifyMEPPorts"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("portsData", "executionResults"),
        reviewed="97d357a2122192e1d6c7",
    ),
    ("tapir", "ModifyMEPPreferenceTables"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(
            OutcomeList("addedTables"),
            OutcomeList("tables"),
            OutcomeList("deletedTables"),
        ),
        reason="Added, modified and deleted tables yield independent outcome lists.",
        reviewed="c191bd09b50c70fc9a96",
    ),
    ("tapir", "ModifyMEPRoutingElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("routingElementsData", "executionResults"),
        reviewed="e76d69d6a39652f1f680",
    ),
    ("tapir", "ModifyMEPSystemGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("systemGroupsData", "executionResults"),
        reviewed="9b0a55f83bff483d6acd",
    ),
    ("tapir", "ModifyMeshes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("meshesData", "executionResults"),
        reviewed="ae29e0911ed888051aef",
    ),
    ("tapir", "ModifyMorphs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("morphsWithDetails", "executionResults"),
        reviewed="2eafa6183da01bd55c99",
    ),
    ("tapir", "ModifyObjects"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("objectsWithDetails", "executionResults"),
        reviewed="598596580f1b0e2cdcf8",
    ),
    ("tapir", "ModifyOpenings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsWithDetails", "executionResults"),
        reviewed="9cde9f9f699f9f9ca645",
    ),
    ("tapir", "ModifyPens"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("pens", "executionResults"),
        reviewed="3b868542c90c4eeebcaf",
    ),
    ("tapir", "ModifyPictures"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("picturesWithDetails", "elements"),
        reason="A changed picture is replaced: elements holds the new IDs.",
        reviewed="b983852249a390ae8448",
    ),
    ("tapir", "ModifyPolylines"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("polylinesWithDetails", "executionResults"),
        reviewed="913e31b5f9fe4177f9a5",
    ),
    ("tapir", "ModifyPropertyValueOfElements"): CommandMetadata(SIZE_BASED, reviewed="0bbbcb8c4cf6328495a2"),
    ("tapir", "ModifyRadialDimensions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("radialDimensionsWithDetails", "executionResults"),
        reviewed="236000bfc234af2ed87e",
    ),
    ("tapir", "ModifyRailings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("railingsWithDetails", "executionResults"),
        reviewed="517c9693351c04b2f752",
    ),
    ("tapir", "ModifyRevisionIssues"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("revisionIssues", "executionResults"),
        reviewed="cddb2b4ee31494f58baa",
    ),
    ("tapir", "ModifyRoofs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("roofsWithDetails", "executionResults"),
        reviewed="bafa8456666f471d35cf",
    ),
    ("tapir", "ModifySections"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("sectionsWithDetails", "executionResults"),
        reviewed="53f0a9c1102b185d0c61",
    ),
    ("tapir", "ModifyShells"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("shellsWithDetails", "executionResults"),
        reviewed="a8a3663f0f07beb7f6fd",
    ),
    ("tapir", "ModifySkylights"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("skylightsWithDetails", "executionResults"),
        reviewed="a6e42eb6a2e633690973",
    ),
    ("tapir", "ModifySlabs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("slabsWithDetails", "executionResults"),
        reviewed="73cf1cc06dc914931bb1",
    ),
    ("tapir", "ModifyStairs"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("stairsWithDetails", "executionResults"),
        reviewed="4984f970e0918b0a5fbe",
    ),
    ("tapir", "ModifyStory"): CommandMetadata(SIZE_BASED, reviewed="12f76933e81f6f6a37be"),
    ("tapir", "ModifyTexts"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("textsWithDetails", "executionResults"),
        reviewed="af2481a47d15f5cbd6f2",
    ),
    ("tapir", "ModifyWalls"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("wallsWithDetails", "executionResults"),
        reviewed="e9e754b13077cd16a766",
    ),
    ("tapir", "ModifyWindows"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("windowsWithDetails", "executionResults"),
        reviewed="d732fdefab19b3237c1c",
    ),
    ("tapir", "ModifyZones"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("zonesWithDetails", "executionResults"),
        reviewed="700de25a37a74ba78ffa",
    ),
    ("tapir", "MoveAttributesAndFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(
            OutcomeList("attributeExecutionResults"),
            OutcomeList("folderExecutionResults"),
        ),
        reason="Each list follows its own input, attributeIds and attributeFolders; there is no shared one.",
        reviewed="bc110be4eac3e8cc80ca",
    ),
    ("tapir", "MoveClassificationItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationItemsToMove", "executionResults"),
        reviewed="e3574692a9ae07778365",
    ),
    ("tapir", "MoveDesignOptionsToAnotherSet"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionAndSetPairs", "executionResults"),
        reviewed="0feeea453a30502ac92b",
    ),
    ("tapir", "MoveElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithMoveVectors", "executionResults"),
        reviewed="53b69191d1bcc001cb0c",
    ),
    ("tapir", "MoveElementsToDesignOptions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementDesignOptionPairs", "executionResults"),
        reviewed="3f074763d7a3ab6824d1",
    ),
    ("tapir", "MoveFavoriteFolder"): CommandMetadata(
        SIZE_BASED,
        reason="folder is one path, not a list of items.",
        reviewed="4f10b7046fd09290314c",
    ),
    ("tapir", "MoveFavorites"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favorites", "executionResults"),
        reason="targetPath is one hierarchical path shared by all favorites.",
        reviewed="1b4c8c61d3c62ae439aa",
    ),
    ("tapir", "MoveGraphicOverrideRules"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRules", "executionResults"),
        reviewed="640b9206c29cd9b83f32",
    ),
    ("tapir", "MoveProjectInfoFields"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoFields", "executionResults"),
        reviewed="1e5536c6b17d26b9b485",
    ),
    ("tapir", "MoveProjectInfoGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoGroups", "executionResults"),
        reviewed="1b115f7f3f15e22f491c",
    ),
    ("tapir", "OpenLibraryPartInEditor"): CommandMetadata(SIZE_BASED, reviewed="a22201e58facaca55260"),
    ("tapir", "OpenProject"): CommandMetadata(SIZE_BASED, reviewed="b971759ab542e3cd2cd0"),
    ("tapir", "PhotoRender"): CommandMetadata(SIZE_BASED, reviewed="96ba11e745c53ce7c76e"),
    ("tapir", "PlaceOpenings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsData", "elements"),
        reviewed="cfdead7794cf8c2248d2",
    ),
    ("tapir", "PrintView"): CommandMetadata(SIZE_BASED, reviewed="5897f104080c6dc74b59"),
    ("tapir", "PublishPublisherSet"): CommandMetadata(
        SIZE_BASED,
        reason="Returns the files written, not one result per navigator item.",
        reviewed="c94ae072e34561fb652b",
    ),
    ("tapir", "ReadFavoritesFile"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="8b597a6f90afc89a8593"),
    ("tapir", "RebuildCurrentDatabase"): CommandMetadata(SIZE_BASED, reviewed="3df119b1adbee7a4a74e"),
    ("tapir", "RebuildMEPRoutingElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("routingElements", "elements"),
        reviewed="65d3264f7d0bfefac043",
    ),
    ("tapir", "RebuildView"): CommandMetadata(SIZE_BASED, reviewed="79cc4f436d88244d7270"),
    ("tapir", "RecreateAngleDimensions"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("angleDimensions", "results"),
        reviewed="1016b125c4cd92d223c3",
    ),
    ("tapir", "RecreateCurtainWalls"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("curtainWalls", "results"),
        reviewed="d74c54f8b2bbff92f4a9",
    ),
    ("tapir", "RecreateDoors"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("doors", "results"),
        reviewed="56221937e156905224b9",
    ),
    ("tapir", "RecreateRailings"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("railings", "results"),
        reviewed="f403efee176c75f0269b",
    ),
    ("tapir", "RecreateSkylights"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("skylights", "results"),
        reviewed="38182730f4b4c37c995b",
    ),
    ("tapir", "RecreateStairs"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("stairs", "results"),
        reviewed="abf32c978aeb7f1aa3b3",
    ),
    ("tapir", "RecreateWindows"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("windows", "results"),
        reviewed="f4cffa7b356dc0b6acf1",
    ),
    ("tapir", "RecreateZones"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("zones", "results"),
        reviewed="c4a4f483cfd8524ba809",
    ),
    ("tapir", "RedrawCurrentDatabase"): CommandMetadata(SIZE_BASED, reviewed="1becb8e512fd14e7b224"),
    ("tapir", "RefreshElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="33798aeb525002f2bab4",
    ),
    ("tapir", "RegularizePolygons"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("polygons", "results"),
        reviewed="845da6ce7c7f0afbe5c2",
    ),
    ("tapir", "RegularizePolylines"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("polylines", "results"),
        reviewed="6e36e2c6f36b18c0bad5",
    ),
    ("tapir", "ReindexAttributes"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("attributes", "attributes"),
        reviewed="5605bfe7cb79770a6718",
    ),
    ("tapir", "ReindexLayers"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("layers", "layers"),
        reviewed="1340d3172fe045b892ae",
    ),
    ("tapir", "ReleaseElementState"): CommandMetadata(SIZE_BASED, reviewed="c47c82828b9d451d89e2"),
    ("tapir", "ReleaseElements"): CommandMetadata(SIZE_BASED, reviewed="fd9d9b99e93b7bafe2db"),
    ("tapir", "ReleaseHotlinkCacheManagement"): CommandMetadata(SIZE_BASED, reviewed="f62ef4af0ca8946aac54"),
    ("tapir", "ReleaseLockableObjectSet"): CommandMetadata(SIZE_BASED, reviewed="eae84795dacb2ee866f2"),
    ("tapir", "ReleaseProjectData"): CommandMetadata(SIZE_BASED, reviewed="bae1347e60ac1657fc48"),
    ("tapir", "ReloadLibraries"): CommandMetadata(SIZE_BASED, reviewed="91104ccee2af67172e3a"),
    ("tapir", "RemoveElementNotificationClient"): CommandMetadata(SIZE_BASED, reviewed="5790dad4fea7ecbead04"),
    ("tapir", "RemoveElementTrimDirection"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementPairs", "executionResults"),
        reviewed="24461c7ff65bc75b676a",
    ),
    ("tapir", "RemoveElementTrims"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementPairs", "executionResults"),
        inline_if_true="dryRun",
        reviewed="e06cde2b6600c4c77f72",
    ),
    ("tapir", "RemoveIFCClassificationReferencesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCClassificationReferences", "executionResults"),
        inline_if_true="dryRun",
        reviewed="b73716cfd3dc8c7c896e",
    ),
    ("tapir", "RemoveIFCPropertiesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCProperties", "executionResults"),
        inline_if_true="dryRun",
        reviewed="9191b3689d7d357a07c4",
    ),
    ("tapir", "RemovePropertyFromAttributes"): CommandMetadata(SIZE_BASED, reviewed="7d6dbecf74ea60453054"),
    ("tapir", "RemoveSolidElementLinks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("solidLinks", "executionResults"),
        inline_if_true="dryRun",
        reviewed="6f190b43b9913fa14b6e",
    ),
    ("tapir", "RenameAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributes", "executionResults"),
        reviewed="8367bf2514d0442d1cb7",
    ),
    ("tapir", "RenameDesignOptionCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionCombinations", "executionResults"),
        reviewed="cecfa7fcef6d8ade82a9",
    ),
    ("tapir", "RenameDesignOptionSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionSets", "executionResults"),
        reviewed="b3e11f2f5a616acf0bc7",
    ),
    ("tapir", "RenameDesignOptions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptions", "executionResults"),
        reviewed="3e9d1a9225ce4eef52a8",
    ),
    ("tapir", "RenameFavoriteFolder"): CommandMetadata(SIZE_BASED, reviewed="8c71258e97659070fc12"),
    ("tapir", "RenameFavorites"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("renames", "executionResults"),
        reviewed="3a7f9151429decb071bc",
    ),
    ("tapir", "RenameGraphicOverrideRuleGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("ruleGroups", "executionResults"),
        reviewed="d67ecffb5aff8bf0c75b",
    ),
    ("tapir", "RenameNavigatorItem"): CommandMetadata(SIZE_BASED, reviewed="a245818de86ca2a2bdd0"),
    ("tapir", "RenameProjectInfoFields"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoFields", "executionResults"),
        reviewed="2aefa614c7d35c8fb9e1",
    ),
    ("tapir", "RenameProjectInfoGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("projectInfoGroups", "executionResults"),
        reviewed="3f84330ba23b8a8da0d6",
    ),
    ("tapir", "ReorderDesignOptionSets"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptionSets", "executionResults"),
        reviewed="3dad58b27bc922cb64c9",
    ),
    ("tapir", "ReorderDesignOptionsInSet"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("designOptions", "executionResults"),
        reviewed="bf95d6d0dcbeb4a4a76e",
    ),
    ("tapir", "ReorderNavigatorItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("orderedNavigatorItemIds", "executionResults"),
        reviewed="d82dfd6eb7dea06a48b1",
    ),
    ("tapir", "RequestProjectData"): CommandMetadata(SIZE_BASED, reviewed="857cbdbe908d94626f98"),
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
    ("tapir", "ResetLibraries"): CommandMetadata(SIZE_BASED, reviewed="b27117c73ece7fa53d6c"),
    ("tapir", "ResetZoom"): CommandMetadata(SIZE_BASED, reviewed="1da08222e87469e0c962"),
    ("tapir", "ResolveNames"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("names", "results"),
        reviewed="2e7976675715cbe15679",
    ),
    ("tapir", "RotateCopyElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "copies"),
        reviewed="67522aadf8178a2fe918",
    ),
    ("tapir", "RotateElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithRotations", "executionResults"),
        reviewed="b46c2eb1d1480898bf62",
    ),
    ("tapir", "RunActionCenterChecks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("checks", "executionResults"),
        reviewed="824665934c7fc4891bc3",
    ),
    ("tapir", "RunParameterScriptOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="596893784edc1e3070d0",
    ),
    ("tapir", "SaveAsModuleFile"): CommandMetadata(SIZE_BASED, reviewed="4861e4df57e68d32b194"),
    ("tapir", "SaveCurrentWindowAsImage"): CommandMetadata(SIZE_BASED, reviewed="8ce11d1e91a67fe1b7e0"),
    ("tapir", "SaveProject"): CommandMetadata(SIZE_BASED, reviewed="b3b9a5d144e74e8bee2a"),
    ("tapir", "SaveProjectAsArchive"): CommandMetadata(SIZE_BASED, reviewed="2a5a770f9e0bb4ac5f6f"),
    ("tapir", "ScaleElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="19283f25da7445b45084",
    ),
    ("tapir", "ScreenToModel"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("screenPoints", "coordinates"),
        reviewed="a74e8293ac034fbfb711",
    ),
    ("tapir", "SearchFavorites"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="1468291714b495187640"),
    ("tapir", "SearchLibraryParts"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="375e3051aa2a597601f3"),
    ("tapir", "SearchProperties"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="ff6921c3747d2f97bdd8"),
    ("tapir", "Set3DCutPlanes"): CommandMetadata(SIZE_BASED, reviewed="71843e110fd24d0af0e6"),
    ("tapir", "Set3DCutawayStatus"): CommandMetadata(SIZE_BASED, reviewed="1fa7c5f36d59dfbe6675"),
    ("tapir", "Set3DDocumentSettings"): CommandMetadata(SIZE_BASED, reviewed="8d2be2928d038ce136f3"),
    ("tapir", "Set3DFilterAndCutSettings"): CommandMetadata(SIZE_BASED, reviewed="b7012ac5471b66b4a02a"),
    ("tapir", "Set3DProjectionSettings"): CommandMetadata(SIZE_BASED, reviewed="b33efb781d332975766f"),
    ("tapir", "Set3DWindowSettings"): CommandMetadata(SIZE_BASED, reviewed="9095b0d673a863bd71ce"),
    ("tapir", "SetActiveDesignOptionsInCombinations"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("activeDesignOptionsInCombinations", "executionResults"),
        reviewed="da055b1a72d74b3691b5",
    ),
    ("tapir", "SetActiveGraphicalOverrideCombination"): CommandMetadata(SIZE_BASED, reviewed="f1809d355f8d2ac51d20"),
    ("tapir", "SetActiveRenovationFilter"): CommandMetadata(SIZE_BASED, reviewed="9f9a0658587aa880d27f"),
    ("tapir", "SetAnalyticalGenerationSettingsToNoRule"): CommandMetadata(SIZE_BASED, reviewed="ae9cd55296e091d2ca93"),
    ("tapir", "SetAnalyticalReleases"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("releases", "executionResults"),
        reviewed="78d56f7211133714e031",
    ),
    ("tapir", "SetAnalyticalVisibilitySettings"): CommandMetadata(SIZE_BASED, reviewed="d406779f130671165254"),
    ("tapir", "SetArchicadVisibility"): CommandMetadata(SIZE_BASED, reviewed="5e239129888e4d17f702"),
    ("tapir", "SetAutoIntersect"): CommandMetadata(SIZE_BASED, reviewed="cea3c139a89d9e1e1d43"),
    ("tapir", "SetBuiltInPropertyValuesOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults"),),
        reason="One result per property value, attribute by attribute; an attribute can have several.",
        reviewed="f2f3c0440c23a3b8c503",
    ),
    ("tapir", "SetCategoryValuesOfDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults"),),
        inline_if_true="dryRun",
        reason="One result per element type and category value; neither input list aligns alone.",
        reviewed="9dd46d5366e702dbdb64",
    ),
    ("tapir", "SetCategoryValuesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional(
            "elementCategoryValues",
            "executionResults",
        ),
        inline_if_true="dryRun",
        reviewed="7f55c65f9a8f601e02d6",
    ),
    ("tapir", "SetClassificationsOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeClassifications", "executionResults"),
        reviewed="69b997015bd158e478cb",
    ),
    ("tapir", "SetClassificationsOfElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementDefaultClassifications", "executionResults"),
        reviewed="0358b0bb0764ddbd7248",
    ),
    ("tapir", "SetClassificationsOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional(
            "elementClassifications",
            "executionResults",
        ),
        inline_if_true="dryRun",
        reviewed="2487047de11069ffc8ed",
    ),
    ("tapir", "SetCurrentRenderingScene"): CommandMetadata(SIZE_BASED, reviewed="becdc3f00db1dad987e7"),
    ("tapir", "SetCurrentTool"): CommandMetadata(SIZE_BASED, reviewed="afdcc381350f3aab49a1"),
    ("tapir", "SetCurrentWindowDrawingScale"): CommandMetadata(SIZE_BASED, reviewed="495199b1316ccb863408"),
    ("tapir", "SetCustomCurveMemberStretch"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("stretches", "executionResults"),
        reviewed="2964c226b8a58272e4e2",
    ),
    ("tapir", "SetDefaultDesignOption"): CommandMetadata(SIZE_BASED, reviewed="db6781da5be3d27e15f0"),
    ("tapir", "SetDesignOptionCombinationOfViews"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIdsWithCombination", "executionResults"),
        reviewed="e3f04104dee6476135bf",
    ),
    ("tapir", "SetDetailsOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults"),),
        reason="Openings whose drawIndex needs their host moved are handled first, and the results follow that order.",
        reviewed="cc8c365339678a745f8f",
    ),
    ("tapir", "SetDialogAutoClose"): CommandMetadata(SIZE_BASED, reviewed="61ab25b0029c20861a16"),
    ("tapir", "SetDocumentFrom3DDefaults"): CommandMetadata(SIZE_BASED, reviewed="acae8940f2ced91a45e7"),
    ("tapir", "SetElementFields"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithFields", "executionResults"),
        inline_if_true="dryRun",
        reviewed="08f4c6095d7fbd7c47c7",
    ),
    ("tapir", "SetElementInfoStrings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="6b27436007f61c88921c",
    ),
    ("tapir", "SetElementNotificationClient"): CommandMetadata(SIZE_BASED, reviewed="cbaf3a5a2c6276a3bb80"),
    ("tapir", "SetElementUserData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementUserData", "executionResults"),
        reviewed="263e065d77dac21829e1",
    ),
    ("tapir", "SetFieldsOfElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("fieldsOfElementDefaults", "executionResults"),
        inline_if_true="dryRun",
        reviewed="a940f5b9ca4af1ffcc60",
    ),
    ("tapir", "SetGDLDate"): CommandMetadata(SIZE_BASED, reviewed="1c09f57ca5380c137402"),
    ("tapir", "SetGDLParametersOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithGDLParameters", "executionResults"),
        inline_if_true="dryRun",
        reviewed="dbef4b77a84ef3ec4cb0",
    ),
    ("tapir", "SetGeoLocation"): CommandMetadata(SIZE_BASED, reviewed="7f268b5020a44112ed7f"),
    ("tapir", "SetGhostStorySettings"): CommandMetadata(SIZE_BASED, reviewed="efbfdbca2459e45b11b8"),
    ("tapir", "SetGraphicOverrideRuleGroupOrder"): CommandMetadata(SIZE_BASED, reviewed="c670677c5d3271ecf410"),
    ("tapir", "SetGraphicOverrideRuleOrder"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("graphicOverrideRuleGroups", "executionResults"),
        reviewed="f74c8a7bfc4b8d409952",
    ),
    ("tapir", "SetGridSettings"): CommandMetadata(SIZE_BASED, reviewed="3509b668e50c3dfc2c3c"),
    ("tapir", "SetHotlinkDesignOptionTables"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkInstances", "executionResults"),
        reviewed="6265f319c000255002d1",
    ),
    ("tapir", "SetIFCAttributesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCAttributeValues", "executionResults"),
        reviewed="d4162d0e04316822f5e8",
    ),
    ("tapir", "SetIFCClassificationReferencesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCClassificationReferences", "executionResults"),
        reviewed="a6988dd3f756466e4270",
    ),
    ("tapir", "SetIFCPropertiesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementIFCPropertyValues", "executionResults"),
        reviewed="e8752ed9cf5cf7c59822",
    ),
    ("tapir", "SetInteriorElevationsDetails"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("interiorElevationsWithDetails", "executionResults"),
        reviewed="af4cbb7e84ba7826b8b8",
    ),
    ("tapir", "SetLast3DDefaultLevels"): CommandMetadata(
        SIZE_BASED, paired_inputs=("elementTypes", "levels"), reviewed="d58b7dfac94210034230"
    ),
    ("tapir", "SetLayerOfElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layersOfElementDefaults", "executionResults"),
        reviewed="71759e105c204d09d41e",
    ),
    ("tapir", "SetLayoutSettings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("layoutsData", "executionResults"),
        reviewed="56efc5e8026cbe284a58",
    ),
    ("tapir", "SetLibraries"): CommandMetadata(SIZE_BASED, reviewed="b3e4e03b0c5edb4930a5"),
    ("tapir", "SetLibraryPartCustomSection"): CommandMetadata(SIZE_BASED, reviewed="1b02c826094185031fd8"),
    ("tapir", "SetLibraryPartMetadata"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("libraryParts", "executionResults"),
        reviewed="b4da53ddf0b070fdad89",
    ),
    ("tapir", "SetLibraryPartParameters"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("libraryParts", "executionResults"),
        reviewed="ed3b465511f354911bbb",
    ),
    ("tapir", "SetLibraryPartPictureImages"): CommandMetadata(SIZE_BASED, reviewed="14a9549e2d8ed3246c46"),
    ("tapir", "SetLibraryPartPictures"): CommandMetadata(SIZE_BASED, reviewed="2e9f45ee6b67d069c48d"),
    ("tapir", "SetLibraryPartScripts"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("libraryParts", "executionResults"),
        reviewed="c81bb45aec6a259782ec",
    ),
    ("tapir", "SetLinkedPropertyObjectsOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithLinkedPropertyObjects", "executionResults"),
        reviewed="06589d678de5f52d7646",
    ),
    ("tapir", "SetMEPPreferenceTableRows"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("rows", "executionResults"),
        reviewed="a9d613d0904194771b78",
    ),
    ("tapir", "SetMEPRoutingParameters"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="f1eae4d6b9ea605439a9",
    ),
    ("tapir", "SetMarkerLibraryPartOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithMarkerLibraryPart", "executionResults"),
        reviewed="c01ec3cd9ad0fafba7c2",
    ),
    ("tapir", "SetMarkerParametersOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithMarkerParameters", "executionResults"),
        reviewed="f7ea363b75570ac96dca",
    ),
    ("tapir", "SetMarquee"): CommandMetadata(SIZE_BASED, reviewed="2a6f6fd30c0b4c673ac1"),
    ("tapir", "SetMasterLayoutContext"): CommandMetadata(SIZE_BASED, reviewed="c511900a7ebb7a8d4622"),
    ("tapir", "SetOpeningDefault"): CommandMetadata(SIZE_BASED, reviewed="4fd1e38f7b4369db50b3"),
    ("tapir", "SetOpeningDetails"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsWithDetails", "executionResults"),
        reviewed="9e9571db0ce5953687c5",
    ),
    ("tapir", "SetOpeningFloorPlanParameters"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("openingsWithFloorPlanParameters", "executionResults"),
        reviewed="f7e6ae7082945cff39ad",
    ),
    ("tapir", "SetOpeningSymbolParameters"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elements", "executionResults"),
        reviewed="934615a57cce825fb53d",
    ),
    ("tapir", "SetPens"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("pens", "executionResults"),
        reviewed="ba197bd8a7a39cc5880e",
    ),
    ("tapir", "SetPlaceSettings"): CommandMetadata(SIZE_BASED, reviewed="bd533466ebe86a67b967"),
    ("tapir", "SetProfileValuesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithProfileValues", "executionResults"),
        reviewed="607128342c98056b703a",
    ),
    ("tapir", "SetProjectData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("values", "executionResults"),
        reviewed="fcd44b13ece14008bc25",
    ),
    ("tapir", "SetProjectInfoField"): CommandMetadata(SIZE_BASED, reviewed="97c2b37d9c8613e8a34b"),
    ("tapir", "SetProjectNotes"): CommandMetadata(SIZE_BASED, reviewed="bd826ee6053c87ed4afa"),
    ("tapir", "SetProjectPreferences"): CommandMetadata(SIZE_BASED, reviewed="98e3db9f9f2d64904b83"),
    ("tapir", "SetPropertyValueOfAttributes"): CommandMetadata(SIZE_BASED, reviewed="7a0f9ee018fce6c0529d"),
    ("tapir", "SetPropertyValuesOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributePropertyValues", "executionResults"),
        reviewed="6f67317f3ed33d432c07",
    ),
    ("tapir", "SetPropertyValuesOfElementDefaults"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementDefaultPropertyValues", "executionResults"),
        reviewed="4c84bb33c6548f5226be",
    ),
    ("tapir", "SetPropertyValuesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional(
            "elementPropertyValues",
            "executionResults",
        ),
        inline_if_true="dryRun",
        reviewed="42491b1ba95431140277",
    ),
    ("tapir", "SetRenovationStatusOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional(
            "elementsWithRenovationStatus",
            "executionResults",
        ),
        inline_if_true="dryRun",
        reviewed="0fe49028dcbd6f350f4f",
    ),
    ("tapir", "SetSectionsAndElevationsDetails"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithDetails", "executionResults"),
        reviewed="3cc9820f4924764eec36",
    ),
    ("tapir", "SetStairSymbolParametersOfDefaults"): CommandMetadata(
        HANDLE_PREFERRED, positional=Positional("symbols", "executionResults"), reviewed="07b680fbccd4580f828a"
    ),
    ("tapir", "SetStories"): CommandMetadata(
        SIZE_BASED,
        reason="Returns the existing stories a real run would delete.",
        reviewed="1c0d30a05711731cc127",
    ),
    ("tapir", "SetStructureDisplay"): CommandMetadata(SIZE_BASED, reviewed="2ce1d569069c6f01c48a"),
    ("tapir", "SetSuspendGroupsMode"): CommandMetadata(SIZE_BASED, reviewed="05543c049aea900f4da1"),
    ("tapir", "SetURLReferencesOfElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementsWithURLReferences", "executionResults"),
        reviewed="080cb52b0009f08dacca",
    ),
    ("tapir", "SetUserDataOfAttributes"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("attributeIds", "executionResults"),
        reviewed="f7280547cd92f6ab4ca2",
    ),
    ("tapir", "SetUserDataOfGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("groups", "executionResults"),
        reviewed="c7acc1bf6c3085ed7a12",
    ),
    ("tapir", "SetViewOptions"): CommandMetadata(SIZE_BASED, reviewed="39f9bd01cc70cf528148"),
    ("tapir", "SetViewRotation"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIdsWithRotation", "executionResults"),
        reviewed="ebd6087d54b3b2bae689",
    ),
    ("tapir", "SetViewSettings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("navigatorItemIdsWithViewSettings", "executionResults"),
        reviewed="29e72d1933952b5bc9ee",
    ),
    ("tapir", "SetZoneLabelingSettings"): CommandMetadata(SIZE_BASED, reviewed="090dee331db93e8131a3"),
    ("tapir", "SetZoneStampOfDefaults"): CommandMetadata(SIZE_BASED, reviewed="9fcbf4ae625030fac622"),
    ("tapir", "SetZoom"): CommandMetadata(SIZE_BASED, reviewed="23f638870d42ba0233fb"),
    ("tapir", "ShowAlert"): CommandMetadata(SIZE_BASED, reviewed="37b64d41eb759a78bc65"),
    ("tapir", "ShowElementsIn3D"): CommandMetadata(SIZE_BASED, reviewed="c42390208c5d27851f93"),
    ("tapir", "ShowNotificationBubble"): CommandMetadata(SIZE_BASED, reviewed="22ed2e8c72849bc2507c"),
    ("tapir", "SolveStairBaseline"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("stairsData", "solutions"),
        reviewed="1533da759bfbd248819e",
    ),
    ("tapir", "SplitElements"): CommandMetadata(
        SIZE_BASED,
        positional=Positional("elements", "results"),
        reviewed="6bcf40933cee65738c8e",
    ),
    ("tapir", "StoreModulData"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("modulData", "executionResults"),
        reviewed="e43ba818800738bccd6e",
    ),
    ("tapir", "StoreViewSettings"): CommandMetadata(SIZE_BASED, reviewed="680118ed76a90290df51"),
    ("tapir", "TeamworkReceive"): CommandMetadata(SIZE_BASED, reviewed="13df1131025e45d828a0"),
    ("tapir", "TeamworkSend"): CommandMetadata(SIZE_BASED, reviewed="ccd57a4b6f4bad68ea27"),
    ("tapir", "TransferMEPSettings"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("targetElements", "executionResults"),
        reviewed="8bd8ccb4837b484b20f4",
    ),
    ("tapir", "TriangulatePolygonsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "triangulations"),
        reviewed="01d61181b09cf28f2282",
    ),
    ("tapir", "TrimElements"): CommandMetadata(SIZE_BASED, reviewed="9a04081e6f3278341685"),
    ("tapir", "UngroupElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("groups", "executionResults"),
        reviewed="934fc1f4b748faf969f0",
    ),
    ("tapir", "UnlinkElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("links", "executionResults"),
        reviewed="32e072c592b9560cbc7e",
    ),
    ("tapir", "UnlockElements"): CommandMetadata(SIZE_BASED, reviewed="308b9bf65a27e45e1919"),
    ("tapir", "UnmergeElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("elementPairs", "executionResults"),
        reviewed="74d54ef8a9d22e8f3ea5",
    ),
    ("tapir", "UpdateAnalyticalModel"): CommandMetadata(SIZE_BASED, reviewed="67b26a19643e90fa556d"),
    ("tapir", "UpdateClassificationItems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationItems", "executionResults"),
        reviewed="892a3e06a916b04ddf58",
    ),
    ("tapir", "UpdateClassificationSystems"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("classificationSystems", "executionResults"),
        reviewed="2ef30eafaec4c80a3f68",
    ),
    ("tapir", "UpdateDrawings"): CommandMetadata(
        HANDLE_PREFERRED, positional=Positional("elements", "executionResults"), reviewed="0dd933caacb1e8152c4c"
    ),
    ("tapir", "UpdateFavoritesFromElements"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("favoritesFromElements", "executionResults"),
        reviewed="9c9632ff5c9f335730a4",
    ),
    ("tapir", "UpdateHotlinks"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("hotlinkNodes", "executionResults"),
        reviewed="e252ea340c61e9da38d6",
    ),
    ("tapir", "UpdateLibraryPartSections"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("sections", "executionResults"),
        reviewed="b99ff58c36578c8233b6",
    ),
    ("tapir", "UpdatePropertyDefinitions"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyDefinitions", "executionResults"),
        reviewed="ecc71e3642c072f93d93",
    ),
    ("tapir", "UpdatePropertyGroups"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("propertyGroups", "executionResults"),
        reviewed="07831b37208351ab9610",
    ),
    ("tapir", "UpdateZones"): CommandMetadata(SIZE_BASED, reviewed="51586217f52ea859782b"),
    ("tapir", "UploadLibrariesToBIMcloud"): CommandMetadata(
        HANDLE_PREFERRED,
        positional=Positional("libraryPaths", "executionResults"),
        reviewed="bc18723d6972843bf07d",
    ),
    ("tapir", "ZoomToElements"): CommandMetadata(SIZE_BASED, reviewed="5aa3c4d73ea033aa2256"),
    ("official", "CloneProjectMapItemToViewMap"): CommandMetadata(SIZE_BASED, reviewed="e70bb152ee251d23a112"),
    ("official", "CreateLayout"): CommandMetadata(SIZE_BASED, reviewed="a37c8ee8a19e50d53ef9"),
    ("official", "CreateLayoutSubset"): CommandMetadata(SIZE_BASED, reviewed="389cb71f5828908d575e"),
    ("official", "CreateViewMapFolder"): CommandMetadata(SIZE_BASED, reviewed="bf1a923c543c02db6c30"),
    ("official", "GetActivePenTables"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="a9afea3199586013e661"),
    ("official", "GetAllClassificationSystems"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="bebdf6222df3168d3a40"
    ),
    ("official", "GetAllClassificationsInSystem"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="15679ba11dc203f5a5ba"
    ),
    ("official", "GetAllPropertyGroupIds"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="78f12fc254e2a7b00071"
    ),
    ("official", "GetAllPropertyIds"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="471eec16ed4e6c48bdac"
    ),
    ("official", "GetAllPropertyIdsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "propertyIdsOfElements"),
        reviewed="cc4fef9b2340bb0215d9",
    ),
    ("official", "GetAllPropertyNames"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="2e6f60c1164a11f6c756"),
    ("official", "GetAttributeFolderStructure"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="399c60080ad876788fbc"
    ),
    ("official", "GetAttributeFolders"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeFolderIds", "attributeFolders"),
        reviewed="44e9e8e577591f510e9e",
    ),
    ("official", "GetAttributesIndices"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        outcome_lists=(OutcomeList("attributeIndicesAndGuids"),),
        reason="Index and GUID pairs help translate attribute identifiers. Order not documented, and the Archicad used for testing lacks the command.",
        reviewed="fcc92ced6af7075349fa",
    ),
    ("official", "GetBuiltInContainerNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItems"),
        reviewed="afcd1bb7518e9e7076ea",
    ),
    ("official", "GetClassificationItemAvailability"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("classificationItemIds", "classificationItemAvailabilityList"),
        reviewed="66bdffb8e5662422b1d8",
    ),
    ("official", "GetClassificationSystemIds"): CommandMetadata(
        HANDLE_PREFERRED, only_reads=True, reviewed="60baaf6f3499e7071455"
    ),
    ("official", "GetClassificationSystems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("classificationSystemIds", "classificationSystems"),
        reviewed="14cd7ac2c7433c3006ef",
    ),
    ("official", "GetComponentsOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "componentsOfElements"),
        reviewed="06338aec405a4fb5a928",
    ),
    ("official", "GetCompositeAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "attributes"),
        reviewed="9db11e93461e579a38d5",
    ),
    ("official", "GetDetailNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItems"),
        reviewed="ada8e3afb25066d850bc",
    ),
    ("official", "GetDetailsOfClassificationItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("classificationItemIds", "classificationItems"),
        reviewed="31dedd030e6cae918bbb",
    ),
    ("official", "GetDetailsOfProperties"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("properties", "propertyDefinitions"),
        reviewed="155fe4656e560a9e49e4",
    ),
    ("official", "GetDocument3DNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItems"),
        reviewed="db7f2ade6070a57ecd07",
    ),
    ("official", "GetElementsRelatedToZones"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("zones", "elementsRelatedToZones"),
        reviewed="6693860c8d8d1ba23b0f",
    ),
    ("official", "GetElevationNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItems"),
        reviewed="8a4348f5dcbaf2367b1b",
    ),
    ("official", "GetFillAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "attributes"),
        reviewed="75ebf9cf94f66b7b7e98",
    ),
    ("official", "GetInteriorElevationNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItems"),
        reviewed="0af706b0d81bca5a737a",
    ),
    ("official", "GetLayerAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "attributes"),
        reviewed="c0150152b3a228385be5",
    ),
    ("official", "GetLayoutSettings"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="e18dd61605cfaa9f62f2"),
    ("official", "GetLineAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "attributes"),
        reviewed="d11a549f2fb5ac172de8",
    ),
    ("official", "GetNavigatorItemsType"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItemIdAndTypeList"),
        reviewed="80c9c1130a5af1770d2e",
    ),
    ("official", "GetOperationProfileAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        outcome_lists=(OutcomeList("attributes"),),
        reason="Archicad 30 does not document the order of operation profile results.",
        reviewed="6b3001d57bd2f1322c00",
    ),
    ("official", "GetPenTableAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "attributes"),
        reviewed="bbe206f77cd035b5ed53",
    ),
    ("official", "GetProductInfo"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="27236b521c9fcd5512f9"),
    ("official", "GetProfileAttributePreview"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "previewImages"),
        reviewed="36ea5d031469adf86b1b",
    ),
    ("official", "GetPropertyDefinitionAvailability"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("propertyIds", "propertyDefinitionAvailabilityList"),
        reviewed="231bd7afa3348fce38dc",
    ),
    ("official", "GetPropertyGroups"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("propertyGroupIds", "propertyGroups"),
        reviewed="4034acd25feff679e9f4",
    ),
    ("official", "GetPropertyIds"): CommandMetadata(
        HANDLE_PREFERRED,
        only_reads=True,
        positional=Positional("properties", "properties"),
        reviewed="9b908a47d07ce1889863",
    ),
    ("official", "GetPublisherSetNames"): CommandMetadata(SIZE_BASED, only_reads=True, reviewed="9a0708ae751d2ac9de19"),
    ("official", "GetSectionNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItems"),
        reviewed="7fae98426114b1c3198f",
    ),
    ("official", "GetStoryNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItems"),
        reviewed="a8aed15639190177b495",
    ),
    ("official", "GetTypesOfElements"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("elements", "typesOfElements"),
        reviewed="6900e4c360a59d6a0514",
    ),
    ("official", "GetWorksheetNavigatorItems"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("navigatorItemIds", "navigatorItems"),
        reviewed="072984276a29f5921a88",
    ),
    ("official", "GetZoneCategoryAttributes"): CommandMetadata(
        SIZE_BASED,
        only_reads=True,
        positional=Positional("attributeIds", "attributes"),
        reviewed="5b732c08c04e6ea028b8",
    ),
    ("official", "IsAddOnCommandAvailable"): CommandMetadata(
        SIZE_BASED, only_reads=True, reviewed="b89b0a8a0b35e73808b5"
    ),
    ("official", "MoveNavigatorItem"): CommandMetadata(SIZE_BASED, reviewed="e9c50b5ffe6abd72721d"),
    ("official", "RenameAttributeFolders"): CommandMetadata(
        HANDLE_PREFERRED,
        outcome_lists=(OutcomeList("executionResults"),),
        reason="Order not documented and not tested: the command changes the project.",
        reviewed="326889388859ca3e0e5c",
    ),
    ("official", "SetLayoutSettings"): CommandMetadata(SIZE_BASED, reviewed="709c3e769a4a191ee8bf"),
}
