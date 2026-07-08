import { ethers } from "hardhat";

async function main() {
  const [deployer] = await ethers.getSigners();
  console.log("Deployer:", deployer.address);

  const signer = process.env.MATCH_SIGNER_ADDRESS || deployer.address;

  const Token = await ethers.getContractFactory("NoelaToken");
  const token = await Token.deploy(deployer.address);
  await token.waitForDeployment();
  const tokenAddress = await token.getAddress();
  console.log("NoelaToken:", tokenAddress);

  const Match = await ethers.getContractFactory("MatchResult");
  const match = await Match.deploy(tokenAddress, signer, deployer.address);
  await match.waitForDeployment();
  const matchAddress = await match.getAddress();
  console.log("MatchResult:", matchAddress);

  // Allow MatchResult to mint rewards
  const tx = await token.setMinter(matchAddress, true);
  await tx.wait();
  console.log("Minter set on token for MatchResult");

  console.log("\n── Add to .env.local ──");
  console.log(`NEXT_PUBLIC_NOELA_TOKEN_ADDRESS=${tokenAddress}`);
  console.log(`NEXT_PUBLIC_MATCH_RESULT_ADDRESS=${matchAddress}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
