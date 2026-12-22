import canonicalLocations from "../../../docs/tunisia-locations.json";

const EMPTY = Object.freeze([]);

const locationIndex = new Map(
  canonicalLocations.governorates.map(({ name, delegations }) => {
    const delegationEntries = delegations.map((delegation) => [
      delegation.name,
      Object.freeze([...delegation.localities]),
    ]);

    return [
      name,
      {
        delegations: Object.freeze(
          delegationEntries.map(([delegationName]) => delegationName)
        ),
        localities: new Map(delegationEntries),
      },
    ];
  })
);

export const governorates = Object.freeze([...locationIndex.keys()]);

export function getDelegations(governorateName) {
  return locationIndex.get(governorateName)?.delegations ?? EMPTY;
}

export function getLocalities(governorateName, delegationName) {
  return (
    locationIndex.get(governorateName)?.localities.get(delegationName) ?? EMPTY
  );
}

export function isCanonicalLocation(
  governorateName,
  delegationName,
  localityName
) {
  return getLocalities(governorateName, delegationName).includes(localityName);
}
