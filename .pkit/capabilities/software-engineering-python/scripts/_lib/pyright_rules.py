"""Both interpreters: pyright's rules, and the mode from which each is in force, as pyright
1.1.409 ships them ([software-engineering-python:DEC-001-python-floor] points 7 and 8). The
command's side resolves the settings in force from them, and the project interpreter's
side which `# pyright:` comments lower the bundle's settings.

Data alone. pyright has two kinds of rule: one set to a severity, as
`reportOptionalMemberAccess`, in force at any severity other than `none`, and one set on or
off, as `analyzeUnannotatedFunctions`, in force where it is on. Each mode turns on every rule
the mode below it turns on, and the rules listed under it: `off`, `basic`, `standard`, then
`strict`. A rule no mode turns on is in force only where a configuration or a comment sets
it. `enableTypeIgnoreComments`, on in every mode, checks less where it is on, so it is not
among them: the settings in force name it where it is off. The tables follow pyright's
versions, as the README says.
"""

from __future__ import annotations

#: pyright's modes, from the least it checks to the most.
MODES = ("off", "basic", "standard", "strict")

#: The rules each mode adds to the mode before it.
ADDED_BY = {
    "off": (
        "reportMissingImports",
        "reportMissingModuleSource",
        "reportInvalidTypeForm",
        "reportUndefinedVariable",
        "analyzeUnannotatedFunctions",
        "strictParameterNoneValue",
        "disableBytesTypePromotions",
    ),
    "basic": (
        "enableReachabilityAnalysis",
        "reportGeneralTypeIssues",
        "reportWildcardImportFromLibrary",
        "reportAbstractUsage",
        "reportArgumentType",
        "reportAssertTypeFailure",
        "reportAssignmentType",
        "reportAttributeAccessIssue",
        "reportCallIssue",
        "reportInconsistentOverload",
        "reportIndexIssue",
        "reportInvalidTypeArguments",
        "reportNoOverloadImplementation",
        "reportOperatorIssue",
        "reportOptionalSubscript",
        "reportOptionalMemberAccess",
        "reportOptionalCall",
        "reportOptionalIterable",
        "reportOptionalContextManager",
        "reportOptionalOperand",
        "reportRedeclaration",
        "reportReturnType",
        "reportTypedDictNotRequiredAccess",
        "reportPrivateImportUsage",
        "reportInvalidStringEscapeSequence",
        "reportInvalidTypeVarUse",
        "reportAssertAlwaysTrue",
        "reportSelfClsParameterName",
        "reportUnboundVariable",
        "reportUnhashable",
        "reportUnsupportedDunderAll",
        "reportUnusedCoroutine",
        "reportUnusedExcept",
        "reportUnusedExpression",
    ),
    "standard": (
        "reportFunctionMemberAccess",
        "reportIncompatibleMethodOverride",
        "reportIncompatibleVariableOverride",
        "reportOverlappingOverload",
        "reportPossiblyUnboundVariable",
    ),
    "strict": (
        "reportMissingTypeStubs",
        "reportUnusedImport",
        "reportUnusedClass",
        "reportUnusedFunction",
        "reportUnusedVariable",
        "reportDuplicateImport",
        "reportUntypedFunctionDecorator",
        "reportUntypedClassDecorator",
        "reportUntypedBaseClass",
        "reportUntypedNamedTuple",
        "reportPrivateUsage",
        "reportTypeCommentUsage",
        "reportConstantRedefinition",
        "reportDeprecated",
        "reportInconsistentConstructor",
        "reportUnknownParameterType",
        "reportUnknownArgumentType",
        "reportUnknownLambdaType",
        "reportUnknownVariableType",
        "reportUnknownMemberType",
        "reportMissingParameterType",
        "reportMissingTypeArgument",
        "reportUnnecessaryIsInstance",
        "reportUnnecessaryCast",
        "reportUnnecessaryComparison",
        "reportUnnecessaryContains",
        "reportInvalidStubStatement",
        "reportIncompleteStub",
        "reportMatchNotExhaustive",
        "strictListInference",
        "strictSetInference",
        "strictDictionaryInference",
    ),
}

#: The rules no mode turns on.
NEVER_ON = (
    "reportPropertyTypeMismatch",
    "reportImportCycles",
    "reportMissingSuperCall",
    "reportUninitializedInstanceVariable",
    "reportCallInDefaultInitializer",
    "reportImplicitStringConcatenation",
    "reportUnusedCallResult",
    "reportUnnecessaryTypeIgnoreComment",
    "reportUnreachable",
    "reportImplicitOverride",
    "enableExperimentalFeatures",
    "deprecateTypingAliases",
)

#: The rules set on or off, rather than to a severity.
SWITCHES = frozenset(
    {
        "analyzeUnannotatedFunctions",
        "strictParameterNoneValue",
        "disableBytesTypePromotions",
        "enableReachabilityAnalysis",
        "strictListInference",
        "strictSetInference",
        "strictDictionaryInference",
        "enableExperimentalFeatures",
        "deprecateTypingAliases",
    }
)

#: The rules only a configuration sets: pyright reads none of them in a file's comment, and a
#: `strict` path or comment leaves them as they are.
CONFIGURATION_ONLY = frozenset({"enableReachabilityAnalysis"})

#: Every rule pyright knows.
RULES = frozenset({*(rule for rules in ADDED_BY.values() for rule in rules), *NEVER_ON})


def in_force(mode: str) -> frozenset[str]:
    """The rules `mode` turns on."""
    upto = MODES[: MODES.index(mode) + 1]
    return frozenset(rule for each in upto for rule in ADDED_BY[each])
