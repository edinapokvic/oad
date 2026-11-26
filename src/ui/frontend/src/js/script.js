async function getMagicNumber() {
  try
  {
    const response = await fetch("/api/v1/magic-number/");
    if(!response.ok)
    {
      throw new Error("Failed to load answer to life, the universe, and everything!");
    }

    const answer = await response.json();
    
    alert("The answer to life, the universe, and everything is: " + answer);
  }
  catch(error)
  {
    console.error("Error loading the answer to life the universe and everything:", error);
  }
}