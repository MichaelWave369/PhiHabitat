"""Strictly read-only interoperability inventory."""
PROFILES={
 "PhiPopulation":"synthetic demand","PhiMadaPrime":"simulated maintenance workforce",
 "PhiStream":"research data envelope","PhiMarket":"optional economic metadata only",
 "PhiLinux":"execution environment metadata","PhiEmergence":"research hypothesis preview",
 "PhiGenesis":"spatial model metadata","Altermath":"mathematical model preview",
 "PhiField":"synthetic environment observations","PhiLemma":"formal check context",
 "PhiLibertas":"provenance and dissent","PhiInfinitum":"research finding preview",
 "PhiVital369":"synthetic physiology relationships","PhiVitaNova":"adaptation research",
 "PhiPropulsion":"modeled energy metadata","SuperPhiVessel":"local visualization"}
CONTRACTS=[dict(schema="phihabitat.preview.v1",name=k,purpose=v,status="local_preview_only",
                live="unavailable",authority="none",dispatch=False,transactions=False)
           for k,v in PROFILES.items()]
